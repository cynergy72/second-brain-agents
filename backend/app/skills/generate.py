"""Fill a skill's skeleton outputs using KB context + params via the LLM."""
from __future__ import annotations

import json
import math

from app.llm import ollama_client, vector_search
from app.skills.models import GenerateResult, SkillDef

SYSTEM = "너는 시스템 구성 자료를 만드는 어시스턴트다. 항상 유효한 JSON만 반환한다."


def _kb_context(skill: SkillDef, params: dict) -> str:
    query = " ".join(str(params.get(k, "")) for k in ("system_name", "tcore", "tier")).strip()
    query = query or skill.name
    sources = vector_search.search(query, top_k=6, category=skill.category)
    if not sources:
        return "(관련 참고 문서 없음)"
    return "\n\n".join(f"[{i + 1}] {s.snippet}" for i, s in enumerate(sources))


def _build_prompt(skill: SkillDef, params: dict, context: str) -> str:
    skeleton_outputs = _select_outputs(skill.outputs, params)
    skeleton = json.dumps({"outputs": skeleton_outputs}, ensure_ascii=False, indent=2)
    param_lines = "\n".join(f"- {k}: {v}" for k, v in params.items() if v)
    return (
        f"{skill.instructions}\n\n"
        f"## 파라미터\n{param_lines or '(없음)'}\n\n"
        f"## 참고 문서\n{context}\n\n"
        f"## Skeleton (이 구조의 값을 채워서 동일 구조로 반환)\n{skeleton}\n"
    )


def _parse(raw: str) -> list[dict] | None:
    raw = raw.strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        obj = json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return None
    outs = obj.get("outputs")
    return outs if isinstance(outs, list) and outs else None


def _major_len(o: dict) -> int:
    t = o.get("type")
    if t == "grid":
        return len(o.get("rows", []))
    if t == "matrix":
        return len(o.get("metrics", []))
    return len(o.get("groups", []))  # bom_table


def _reconcile(skeleton: list[dict], llm: list[dict]) -> list[dict]:
    """Keep the LLM output per slot only if it preserves the skeleton's structure;
    otherwise fall back to the skeleton so the full template survives a weak model."""
    out: list[dict] = []
    for i, sk in enumerate(skeleton):
        lo = llm[i] if i < len(llm) else None
        if not lo or not _compatible_output(sk, lo):
            out.append(sk)
        else:
            out.append(lo)
    out.extend(llm[len(skeleton):])  # allow extra outputs the LLM added
    return out


def _compatible_output(sk: dict, lo: dict) -> bool:
    if lo.get("type") != sk.get("type") or _major_len(lo) < _major_len(sk):
        return False
    if sk.get("type") == "matrix":
        return len(lo.get("configs", [])) >= len(sk.get("configs", []))
    return True


def generate(skill: SkillDef, params: dict) -> GenerateResult:
    params = _normalized_params(params)
    context = _kb_context(skill, params)
    prompt = _build_prompt(skill, params, context)
    skeleton_outputs = _select_outputs(skill.outputs, params)

    outputs: list[dict] | None = None
    try:
        raw = ollama_client.generate(prompt, system=SYSTEM, json_mode=True)
        outputs = _parse(raw)
    except Exception:
        outputs = None

    # Reconcile against the skeleton (or fall back entirely) so structure is intact.
    outputs = _reconcile(skeleton_outputs, outputs) if outputs else skeleton_outputs
    outputs = _apply_deterministic_params(outputs, params)

    title = params.get("system_name") or skill.name
    return GenerateResult(skill_id=skill.id, title=str(title), outputs=outputs)


def _select_outputs(outputs: list[dict], params: dict) -> list[dict]:
    """Choose VM vs appliance skeletons while keeping older skills unchanged."""
    config_type = str(
        params.get("config_type") or params.get("type") or params.get("model_type") or ""
    ).strip().lower()
    if not config_type:
        return outputs
    wants_appliance = any(token in config_type for token in ("appliance", "어플", "어플라이언스"))
    wants_vm = any(token in config_type for token in ("vm", "virtual", "가상", "vmware"))
    if wants_appliance:
        selected = [o for o in outputs if o.get("title") == "어플라이언스 모델 구성표"]
        return selected or outputs
    if wants_vm:
        vm_nodes = str(params.get("vm_physical_nodes") or "").strip()
        include_vm_detail = vm_nodes in {"1개", "1", "2개 이상", "2", "2+"}
        selected = [
            o
            for o in outputs
            if o.get("title") != "어플라이언스 모델 구성표"
            and (include_vm_detail or o.get("title") != "VM 구성 상세표")
        ]
        return selected or outputs
    return outputs


def _apply_deterministic_params(outputs: list[dict], params: dict) -> list[dict]:
    tcore = _tcore_value(params.get("tcore"))
    tier = str(params.get("tier") or "").strip()
    system_name = str(params.get("system_name") or "").strip()
    appliance_nodes = _appliance_nodes(params.get("appliance_nodes"))
    appliance_active_cores = _appliance_active_cores(
        appliance_nodes=appliance_nodes,
        cod_percent=_positive_float(params.get("cod_percent"), default=60),
    )
    drive_type = _drive_tb(params.get("drive_type"))
    drives = _drives_count(params.get("drives"))
    vm_physical_nodes = str(params.get("vm_physical_nodes") or "").strip()
    is_single_vm_node = vm_physical_nodes in {"1개", "1"}
    vm_count = _vm_count(
        params.get("vm_count"),
        default=(9 if vm_physical_nodes == "2개 이상" else 1),
    )
    vm_physical_core = _positive_int(
        params.get("vm_physical_core"),
        default=(26 if vm_physical_nodes == "2개 이상" else 12),
    )
    vm_total_physical_cores = vm_count * vm_physical_core
    vm_pdisk_gb = _positive_int(params.get("vm_pdisk_gb"), default=2780)
    vm_pcore_per_vm = _positive_int(params.get("vm_pcore_per_vm"), default=6)
    vm_memory_gb_per_vm = _positive_int(params.get("vm_memory_gb_per_vm"), default=128)
    vm_pdisk_gb_per_vm = _positive_int(params.get("vm_pdisk_gb_per_vm"), default=100)
    vm_luns_per_vm = _positive_int(params.get("vm_luns_per_vm"), default=6)
    if is_single_vm_node:
        vm_total_physical_cores = vm_pcore_per_vm * 2
        vm_metrics = _vm_sizing_metrics(
            vm_count=2,
            physical_core=vm_pcore_per_vm,
            memory_gb=vm_memory_gb_per_vm,
            pdisk_gb=vm_pdisk_gb_per_vm,
            luns=vm_luns_per_vm,
        )
    else:
        vm_metrics = _vm_sizing_metrics(
            vm_count=vm_count,
            physical_core=vm_physical_core,
            memory_gb=384,
            pdisk_gb=vm_pdisk_gb,
            luns=12,
        )
    if not any([tcore, tier, system_name, appliance_nodes, drive_type, drives, vm_physical_nodes, vm_count]):
        return outputs
    patched = json.loads(json.dumps(outputs, ensure_ascii=False))
    for output in patched:
        if output.get("type") == "grid" and output.get("title") == "어플라이언스 모델 구성표":
            _patch_appliance_grid(
                output,
                tcore=tcore,
                tier=tier,
                system_name=system_name,
                appliance_nodes=appliance_nodes,
                appliance_active_cores=appliance_active_cores,
                drive_type=drive_type,
                drives=drives,
            )
        elif output.get("type") == "grid" and output.get("title") == "VM 구성 상세표":
            if is_single_vm_node:
                _patch_single_node_vm_detail_grid(
                    output,
                    pcore_per_vm=vm_pcore_per_vm,
                    memory_gb_per_vm=vm_memory_gb_per_vm,
                    pdisk_gb_per_vm=vm_pdisk_gb_per_vm,
                    luns_per_vm=vm_luns_per_vm,
                )
            else:
                _patch_vm_detail_grid(
                    output,
                    vm_count=vm_count,
                    physical_core=vm_physical_core,
                    pdisk_gb=vm_pdisk_gb,
                )
        elif output.get("type") == "matrix":
            _patch_matrix(
                output,
                tcore=tcore,
                tier=tier,
                system_name=system_name,
                active_cpu_cores=vm_total_physical_cores,
                vm_metrics=vm_metrics,
            )
    return patched


def _patch_appliance_grid(
    output: dict,
    *,
    tcore: str | None,
    tier: str,
    system_name: str,
    appliance_nodes: int | None,
    appliance_active_cores: float | None,
    drive_type: float | None,
    drives: int | None,
) -> None:
    rows = output.get("rows") or []
    if system_name and rows:
        cells = rows[0].get("cells") or []
        if len(cells) > 1:
            cells[1]["v"] = system_name
    if tier and len(rows) > 1:
        cells = rows[1].get("cells") or []
        if cells:
            cells[0]["v"] = tier
    maxperm = ((drive_type * drives / 2) * 0.95) if drive_type and drives else None
    cds = (maxperm * 0.8) if maxperm is not None else None
    for row in rows:
        cells = row.get("cells") or []
        if len(cells) < 2:
            continue
        label = str(cells[0].get("v") or "")
        if label == "License":
            if tcore:
                cells[1]["v"] = f"{tcore} TCore"
        elif label == "Nodes":
            if appliance_nodes:
                cells[1]["v"] = f"{appliance_nodes} Nodes + 1 HSN"
        elif label == "Physical CPU Cores":
            if appliance_active_cores is not None:
                cells[1]["v"] = f"{round(appliance_active_cores):,} Cores"
        elif label == "IntelliSphere":
            if tcore:
                cells[1]["v"] = tcore
        elif label == "CDS Size":
            if cds is not None:
                cells[1]["v"] = f"{_fmt_number(cds)} TB"
        elif label == "MaxPerm Size":
            if maxperm is not None:
                cells[1]["v"] = f"{_fmt_number(maxperm)} TB"
        elif label == "Drive Type":
            if drive_type is not None:
                cells[1]["v"] = f"{_fmt_number(drive_type)} TB"
        elif label in {"Drives", "Quique Type"}:
            if drives is not None:
                cells[0]["v"] = "Drives"
                cells[1]["v"] = f"{drives} Drives"


def _patch_matrix(
    output: dict,
    *,
    tcore: str | None,
    tier: str,
    system_name: str,
    active_cpu_cores: int | None = None,
    vm_metrics: dict[str, str] | None = None,
) -> None:
    configs = output.get("configs") or []
    if not configs:
        return
    cfg = configs[0]
    if system_name:
        cfg["title"] = system_name
    if tier:
        cfg["tier"] = tier
    if tcore:
        values = cfg.setdefault("values", {})
        values["License"] = f"{tcore} TCore"
    if active_cpu_cores:
        values = cfg.setdefault("values", {})
        values["Active CPU Cores"] = f"{active_cpu_cores:,} Cores"
    if vm_metrics:
        values = cfg.setdefault("values", {})
        values.update(vm_metrics)


def _patch_vm_detail_grid(output: dict, *, vm_count: int, physical_core: int, pdisk_gb: int) -> None:
    db_vm_count = vm_count
    ram_gb = 384
    amps = 24
    os_disk_gb = 405
    data_disk_gb = pdisk_gb * 12

    rows: list[dict] = [
        {
            "cells": [
                _cell("구분", fill="vmHeader", align="center"),
                _cell("VMs", fill="vmHeader", align="center"),
                _cell("NodeType", fill="vmHeader", align="center"),
                _cell("physical Cores", fill="vmHeader", align="center"),
                _cell("RAM(GB)", fill="vmHeader", align="center"),
                _cell("AMPs", fill="vmHeader", align="center"),
                _cell("OS Disk(GB)", fill="vmHeader", align="center"),
                _cell("Pdisk(GB)", fill="vmHeader", align="center"),
                _cell("DataDisk\n(GB)\n12 LUNs", fill="vmHeader", align="center"),
                _cell("BYNET\n(25G)", fill="vmHeader", align="center"),
                _cell("CLAN\n(25G)", fill="vmHeader", align="center"),
                _cell("ADMIN\n(10G)", fill="vmHeader", align="center"),
            ]
        }
    ]

    for idx in range(1, db_vm_count + 1):
        cells = []
        if idx == 1:
            cells.append(_cell("DB", rowspan=db_vm_count + 1, align="center"))
        cells.extend(
            [
                _cell(f"VM{idx:02d}", align="center"),
                _cell("vTPA", align="center"),
                _cell(_fmt_int(physical_core), align="right", font_color="red"),
                _cell(_fmt_int(ram_gb), align="right"),
                _cell(_fmt_int(amps), align="right"),
                _cell(_fmt_int(os_disk_gb), align="right"),
                _cell(_fmt_int(pdisk_gb), align="right", font_color="red"),
                _cell(_fmt_int(data_disk_gb), align="right"),
                _cell("2", align="right"),
                _cell("2", align="right"),
                _cell("2", align="right"),
            ]
        )
        rows.append({"cells": cells})

    rows.append(
        {
            "cells": [
                _cell("Total", colspan=2, fill="lightblue", align="center"),
                _cell(_fmt_int(physical_core * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(ram_gb * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(amps * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(os_disk_gb * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(pdisk_gb * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(data_disk_gb * db_vm_count), fill="vmTotal", align="right", font_color="red", bold=True),
                _cell(_fmt_int(2 * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(2 * db_vm_count), fill="vmTotal", align="right"),
                _cell(_fmt_int(2 * db_vm_count), fill="vmTotal", align="right"),
            ]
        }
    )

    management_vms = [
        (db_vm_count + 1, "Viewpoint", 6, 32, 500, "2", "2"),
        (db_vm_count + 2, "CMIC", 2, 8, 100, "2", "2"),
        (db_vm_count + 3, "DSC", 6, 32, 500, "2", "2"),
    ]
    for vm_no, node_type, core, ram, os_disk, clan, admin in management_vms:
        cells = []
        if vm_no == db_vm_count + 1:
            cells.append(_cell("관리", rowspan=3, align="center"))
        cells.extend(
            [
                _cell(f"VM{vm_no:02d}", align="center"),
                _cell(node_type, align="center"),
                _cell(_fmt_int(core), align="right"),
                _cell(_fmt_int(ram), align="right"),
                _cell("", align="right"),
                _cell(_fmt_int(os_disk), align="right"),
                _cell("", align="right"),
                _cell("", align="right"),
                _cell("", align="right"),
                _cell(clan, align="right"),
                _cell(admin, align="right"),
            ]
        )
        rows.append({"cells": cells})

    querygrid_vms = [
        (db_vm_count + 4, "QGM", 2, 8, 300, ""),
        (db_vm_count + 5, "QG Edge", 12, 256, 1000, ""),
    ]
    for vm_no, node_type, core, ram, os_disk, admin in querygrid_vms:
        cells = []
        if vm_no == db_vm_count + 4:
            cells.append(_cell("쿼리그리드", rowspan=2, align="center"))
        cells.extend(
            [
                _cell(f"VM{vm_no:02d}", align="center"),
                _cell(node_type, align="center"),
                _cell(_fmt_int(core), align="right"),
                _cell(_fmt_int(ram), align="right"),
                _cell("", align="right"),
                _cell(_fmt_int(os_disk), align="right"),
                _cell("", align="right"),
                _cell("", align="right"),
                _cell("", align="right"),
                _cell("2", align="right"),
                _cell(admin, align="right"),
            ]
        )
        rows.append({"cells": cells})

    output["rows"] = rows


def _patch_single_node_vm_detail_grid(
    output: dict,
    *,
    pcore_per_vm: int,
    memory_gb_per_vm: int,
    pdisk_gb_per_vm: int,
    luns_per_vm: int,
) -> None:
    db_vm_count = 2
    amps = 4
    os_disk_gb = 328
    data_disk_gb = pdisk_gb_per_vm * luns_per_vm
    db_vcpu_total = pcore_per_vm * db_vm_count
    db_ram_total = memory_gb_per_vm * db_vm_count
    db_amps_total = amps * db_vm_count
    db_os_disk_total = os_disk_gb * db_vm_count
    db_data_disk_total = data_disk_gb * db_vm_count

    output["column_widths"] = [13, 24, 10, 12, 10, 15, 13, 10, 15]
    rows: list[dict] = [
        {
            "cells": [
                _cell("VMs", fill="vmHeader", align="center"),
                _cell("NodeType", fill="vmHeader", align="center"),
                _cell("vCPU", fill="vmHeader", align="center"),
                _cell("RAM(GB)", fill="vmHeader", align="center"),
                _cell("AMPs", fill="vmHeader", align="center"),
                _cell("OS Disk(GB)", fill="vmHeader", align="center"),
                _cell("Pdisk(GB)", fill="vmHeader", align="center"),
                _cell("LUNs", fill="vmHeader", align="center"),
                _cell("DataDisk\n(GB)", fill="vmHeader", align="center"),
            ]
        }
    ]

    for idx in range(1, db_vm_count + 1):
        rows.append(
            {
                "cells": [
                    _cell(f"VM{idx:02d}", align="center"),
                    _cell(f"DB Server{idx}", align="center"),
                    _cell(_fmt_int(pcore_per_vm), align="right", font_color="red"),
                    _cell(_fmt_int(memory_gb_per_vm), align="right", font_color="red"),
                    _cell(_fmt_int(amps), align="right"),
                    _cell(_fmt_int(os_disk_gb), align="right"),
                    _cell(_fmt_int(pdisk_gb_per_vm), align="right", font_color="red"),
                    _cell(_fmt_int(luns_per_vm), align="right", font_color="red"),
                    _cell(_fmt_int(data_disk_gb), align="right"),
                ]
            }
        )

    rows.append(
        {
            "cells": [
                _cell("Sub Total", colspan=2, fill="lightblue", align="center"),
                _cell(_fmt_int(db_vcpu_total), fill="gray", align="right"),
                _cell(_fmt_int(db_ram_total), fill="gray", align="right"),
                _cell(_fmt_int(db_amps_total), fill="gray", align="right"),
                _cell(_fmt_int(db_os_disk_total), fill="gray", align="right"),
                _cell("", fill="gray", align="right"),
                _cell("", fill="gray", align="right"),
                _cell(
                    _fmt_int(db_data_disk_total),
                    fill="gray",
                    align="right",
                    bold=True,
                    font_color="red",
                ),
            ]
        }
    )
    rows.append({"cells": [_cell("", align="center") for _ in range(9)]})

    for vm_no, node_type, vcpu, ram, os_disk in [
        (3, "통합모니터링", 4, 16, 500),
        (4, "시스템모니터링", 1, 4, 100),
        (5, "쿼리그리드매니저", 2, 8, 300),
        (6, "Edge(쿼리그리드-ETL)", 6, 32, 500),
    ]:
        rows.append(
            {
                "cells": [
                    _cell(f"VM{vm_no:02d}", align="center"),
                    _cell(node_type, align="center"),
                    _cell(_fmt_int(vcpu), align="right"),
                    _cell(_fmt_int(ram), align="right"),
                    _cell("", align="right"),
                    _cell(_fmt_int(os_disk), align="right"),
                    _cell("", align="right"),
                    _cell("", align="right"),
                    _cell("", align="right"),
                ]
            }
        )

    rows.append(
        {
            "cells": [
                _cell("Sub Total", colspan=2, fill="lightblue", align="center"),
                _cell("13", fill="gray", align="right"),
                _cell("60", fill="gray", align="right"),
                _cell("-", fill="gray", align="right"),
                _cell("800", fill="gray", align="right"),
                _cell("", fill="gray", align="right"),
                _cell("", fill="gray", align="right"),
                _cell("-", fill="gray", align="right", bold=True, font_color="red"),
            ]
        }
    )
    rows.append(
        {
            "cells": [
                _cell("Total", colspan=2, fill="gold", align="center"),
                _cell(_fmt_int(db_vcpu_total + 13), fill="vmTotal", align="right"),
                _cell(_fmt_int(db_ram_total + 60), fill="vmTotal", align="right"),
                _cell("", fill="vmTotal", align="right"),
                _cell(_fmt_int(db_os_disk_total + 800), fill="vmTotal", align="right"),
                _cell("", fill="vmTotal", align="right"),
                _cell("", fill="vmTotal", align="right"),
                _cell(
                    _fmt_int(db_data_disk_total),
                    fill="vmTotal",
                    align="right",
                    bold=True,
                    font_color="red",
                ),
            ]
        }
    )

    output["rows"] = rows


def _vm_sizing_metrics(
    *,
    vm_count: int,
    physical_core: int,
    memory_gb: int,
    pdisk_gb: int,
    luns: int,
) -> dict[str, str]:
    data_disk_gb = pdisk_gb * luns
    total_data_disk_gb = data_disk_gb * vm_count
    maxperm_tb = (total_data_disk_gb / 1024) * 0.95
    cds_tb = maxperm_tb * 0.8
    return {
        "Nodes": str(vm_count),
        "Active CPU Cores": f"{physical_core * vm_count:,} Cores",
        "Memory": f"{memory_gb * vm_count:,} GiB",
        "CDS Size": f"{_fmt_number(cds_tb)} TB",
        "MaxPerm Size": f"{_fmt_number(maxperm_tb)} TB",
        "Drive Type": "",
        "Quique Type": "",
    }


def _cell(
    value: object,
    *,
    colspan: int = 1,
    rowspan: int = 1,
    fill: str | None = None,
    align: str = "left",
    bold: bool = False,
    font_color: str | None = None,
) -> dict:
    return {
        "v": str(value),
        "colspan": colspan,
        "rowspan": rowspan,
        "fill": fill,
        "align": align,
        "bold": bold,
        "font_color": font_color,
    }


def _tcore_value(value: object) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    normalized = raw.replace("TCore", "").replace("tcore", "").strip()
    return normalized or None


def _normalized_params(params: dict) -> dict:
    normalized = dict(params)
    normalized["tier"] = _tier_label(normalized.get("tier"))
    normalized["tcore"] = str(_calculated_tcore(normalized))
    if not str(normalized.get("system_name") or "").strip():
        normalized["system_name"] = _derived_system_name(normalized)
    return normalized


def _derived_system_name(params: dict) -> str:
    customer = str(params.get("customer") or "").strip()
    config_type = str(params.get("config_type") or "").strip()
    tcore = _tcore_value(params.get("tcore"))
    parts = [part for part in (customer, config_type, f"{tcore}TCore" if tcore else "") if part]
    return " ".join(parts) + (" 구성" if parts else "")


def _tier_label(value: object) -> str:
    raw = str(value or "").strip() or "Advanced Tier"
    if raw.startswith("17.20 - "):
        return raw
    return f"17.20 - {raw}"


def _calculated_tcore(params: dict) -> int:
    config_type = str(params.get("config_type") or "").strip().lower()
    if config_type == "vm":
        if str(params.get("vm_physical_nodes") or "").strip() in {"1개", "1"}:
            pcore_per_vm = _positive_int(params.get("vm_pcore_per_vm"), default=6)
            return math.floor(pcore_per_vm * 2 * 0.3)
        vm_count = _vm_count(params.get("vm_count"), default=1)
        physical_core = _positive_int(params.get("vm_physical_core"), default=12)
        return math.floor(physical_core * vm_count * 0.3)
    if config_type == "appliance":
        nodes = _appliance_nodes(params.get("appliance_nodes")) or 2
        active_cores = _appliance_active_cores(
            appliance_nodes=nodes,
            cod_percent=_positive_float(params.get("cod_percent"), default=60),
        )
        return math.floor((active_cores or 0) * 0.375)
    return _positive_int(params.get("tcore"), default=0)


def _appliance_nodes(value: object) -> int | None:
    raw = str(value or "").strip().replace("Nodes", "").replace("nodes", "").strip()
    if not raw:
        return None
    try:
        nodes = int(raw)
    except ValueError:
        return None
    return nodes if nodes in {2, 4, 6, 8, 12, 16, 24} else None


def _drive_tb(value: object) -> float | None:
    raw = str(value or "").strip().lower().replace("tb", "").strip()
    if not raw:
        return None
    try:
        drive = float(raw)
    except ValueError:
        return None
    return drive if drive in {6.4, 12.8} else None


def _drives_count(value: object) -> int | None:
    raw = str(value or "").strip().replace("Drives", "").replace("drives", "").strip()
    if not raw:
        return None
    try:
        drives = int(raw)
    except ValueError:
        return None
    return drives if drives in {8, 16, 24, 32, 40} else None


def _vm_count(value: object, *, default: int = 9) -> int:
    raw = str(value or "").strip()
    if not raw:
        return default
    try:
        count = int(raw)
    except ValueError:
        return default
    return count if 1 <= count <= 32 else default


def _positive_float(value: object, *, default: float) -> float:
    raw = str(value or "").strip().replace("%", "")
    if not raw:
        return default
    try:
        parsed = float(raw)
    except ValueError:
        return default
    return parsed if parsed > 0 else default


def _appliance_active_cores(*, appliance_nodes: int | None, cod_percent: float) -> float | None:
    if appliance_nodes is None:
        return None
    base_cores = (appliance_nodes / 2) * 96
    return base_cores * (cod_percent / 100)


def _positive_int(value: object, *, default: int) -> int:
    raw = str(value or "").strip().replace(",", "")
    if not raw:
        return default
    try:
        parsed = int(float(raw))
    except ValueError:
        return default
    return parsed if parsed > 0 else default


def _fmt_int(value: int) -> str:
    return f"{value:,}"


def _fmt_number(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text
