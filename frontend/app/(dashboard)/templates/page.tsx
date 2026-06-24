"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Table2, ArrowLeft, Sparkles, Download, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import type { BomTable, GenerateResult, Grid, Matrix, Skill } from "@/lib/types";

const FILL_HEX: Record<string, { bg: string; fg?: string }> = {
  blue: { bg: "#2E75B6", fg: "#fff" },
  teal: { bg: "#548687", fg: "#fff" },
  brown: { bg: "#B45F06", fg: "#fff" },
  orange: { bg: "#F8CBAD33" },
  olive: { bg: "#C9C20033" },
  gray: { bg: "#D9D9D933" },
  lightblue: { bg: "#B4C6E7", fg: "#14161c" },
  green: { bg: "#C6E0B433" },
  yellow: { bg: "#FFFF00", fg: "#14161c" },
  palegreen: { bg: "#E2F0D9", fg: "#14161c" },
  gold: { bg: "#FFD966", fg: "#14161c" },
  applianceOrange: { bg: "#F47C25", fg: "#fff" },
  applianceTeal: { bg: "#55B4B1", fg: "#fff" },
  vmHeader: { bg: "#D0CECE", fg: "#14161c" },
  vmTotal: { bg: "#FFC000", fg: "#14161c" },
};

const FONT_HEX: Record<string, string> = {
  red: "#ff0000",
  black: "#14161c",
  white: "#ffffff",
};

export default function TemplatesPage() {
  const [skill, setSkill] = useState<Skill | null>(null);
  const { data: skills = [], isLoading } = useQuery({ queryKey: ["skills"], queryFn: api.skills });

  if (!skill) {
    return (
      <div className="mx-auto max-w-5xl">
        <p className="mb-5 text-sm text-muted">
          주제별 스킬을 선택하면 지식베이스를 참조해 엑셀 양식을 자동으로 채워 생성합니다.
        </p>
        {isLoading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {[0, 1].map((i) => (
              <div key={i} className="skeleton h-32 rounded-xl" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {skills.map((s) => (
              <motion.button
                key={s.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                whileHover={{ y: -3 }}
                onClick={() => setSkill(s)}
                className="card flex flex-col gap-3 p-5 text-left transition-shadow hover:shadow-lg"
              >
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--accent-soft)]">
                  <Table2 size={18} className="text-[var(--accent)]" />
                </span>
                <h3 className="text-sm font-semibold">{s.name}</h3>
                <p className="text-xs leading-relaxed text-muted">{s.description}</p>
              </motion.button>
            ))}
          </div>
        )}
      </div>
    );
  }

  return <SkillWorkspace skill={skill} onBack={() => setSkill(null)} />;
}

function SkillWorkspace({ skill, onBack }: { skill: Skill; onBack: () => void }) {
  const [params, setParams] = useState<Record<string, string>>({});
  const [result, setResult] = useState<GenerateResult | null>(null);
  const [generating, setGenerating] = useState(false);
  const [rendering, setRendering] = useState(false);
  const visibleParams = skill.params.filter((p) => shouldShowParam(p.key, params));

  async function generate() {
    setGenerating(true);
    try {
      setResult(await api.generateSkill(skill.id, buildGenerateParams(params)));
    } finally {
      setGenerating(false);
    }
  }

  async function download() {
    if (!result) return;
    setRendering(true);
    try {
      const blob = await api.renderSkill(skill.id, result);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${result.title}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setRendering(false);
    }
  }

  // immutable nested updates
  const patch = (fn: (r: GenerateResult) => void) => {
    if (!result) return;
    const next: GenerateResult = structuredClone(result);
    fn(next);
    setResult(next);
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <button onClick={onBack} className="flex items-center gap-1.5 text-sm text-muted hover:text-fg">
        <ArrowLeft size={15} /> 스킬 목록
      </button>

      <div className="card space-y-4 p-5">
        <h2 className="text-base font-semibold">{skill.name}</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {visibleParams.map((p) =>
            p.options?.length ? (
              <select
                key={p.key}
                value={paramValue(p.key, params)}
                onChange={(e) => setParams((v) => ({ ...v, [p.key]: e.target.value }))}
                className="rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none"
                aria-label={p.label}
              >
                <option value="">
                  {p.label}
                  {p.required ? " *" : ""}
                </option>
                {p.options.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            ) : p.multiline ? (
              <textarea
                key={p.key}
                rows={2}
                placeholder={`${p.label}${p.placeholder ? ` — ${p.placeholder}` : ""}`}
                value={params[p.key] ?? ""}
                onChange={(e) => setParams((v) => ({ ...v, [p.key]: e.target.value }))}
                className="md:col-span-2 rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none placeholder:text-muted"
              />
            ) : (
              <input
                key={p.key}
                placeholder={`${p.label}${p.required ? " *" : ""}${p.placeholder ? ` — ${p.placeholder}` : ""}`}
                value={params[p.key] ?? ""}
                onChange={(e) => setParams((v) => ({ ...v, [p.key]: e.target.value }))}
                className="rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm outline-none placeholder:text-muted"
              />
            ),
          )}
        </div>
        <div className="flex justify-end">
          <button
            onClick={generate}
            disabled={generating}
            className="flex items-center gap-1.5 rounded-xl bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white transition-opacity disabled:opacity-50"
          >
            {generating ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
            {generating ? "생성 중…" : result ? "다시 생성" : "생성"}
          </button>
        </div>
      </div>

      {result && (
        <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="space-y-5">
          <div className="flex items-center justify-between">
            <p className="text-xs text-muted">
              셀을 클릭해 직접 수정한 뒤 다운로드하세요 (KB 자동 채움 + 수동 보완).
            </p>
            <button
              onClick={download}
              disabled={rendering}
              className="flex items-center gap-1.5 rounded-xl border border-border bg-surface-2 px-4 py-2 text-sm font-medium transition-colors hover:text-[var(--accent)] disabled:opacity-50"
            >
              {rendering ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
              엑셀 다운로드
            </button>
          </div>

          {result.outputs.map((out, oi) =>
            out.type === "grid" ? (
              <GridEditor
                key={oi}
                grid={out as Grid}
                onCell={(r, c, v) =>
                  patch((res) => {
                    (res.outputs[oi] as Grid).rows[r].cells[c].v = v;
                  })
                }
              />
            ) : out.type === "bom_table" ? (
              <BomEditor
                key={oi}
                table={out as BomTable}
                onCell={(g, r, f, v) =>
                  patch((res) => {
                    (res.outputs[oi] as BomTable).groups[g].rows[r][f] = v;
                  })
                }
                onGroup={(g, f, v) =>
                  patch((res) => {
                    (res.outputs[oi] as BomTable).groups[g][f] = v;
                  })
                }
              />
            ) : (
              <MatrixEditor
                key={oi}
                matrix={out as Matrix}
                onValue={(ci, metric, v) =>
                  patch((res) => {
                    (res.outputs[oi] as Matrix).configs[ci].values[metric] = v;
                  })
                }
                onConfig={(ci, f, v) =>
                  patch((res) => {
                    (res.outputs[oi] as Matrix).configs[ci][f] = v;
                  })
                }
              />
            ),
          )}
        </motion.div>
      )}
    </div>
  );
}

const cellCls =
  "w-full bg-transparent px-2 py-1.5 text-xs outline-none focus:bg-[var(--accent-soft)] rounded";

function GridEditor({
  grid,
  onCell,
}: {
  grid: Grid;
  onCell: (r: number, c: number, v: string) => void;
}) {
  return (
    <div className="card overflow-hidden">
      <div className="border-b border-border px-4 py-2.5 text-sm font-semibold">{grid.title}</div>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-xs">
          <tbody>
            {grid.rows.map((row, ri) => (
              <tr key={ri}>
                {row.cells.map((cell, ci) => {
                  const preset = cell.fill ? FILL_HEX[cell.fill] : undefined;
                  return (
                    <td
                      key={ci}
                      rowSpan={cell.rowspan && cell.rowspan > 1 ? cell.rowspan : undefined}
                      colSpan={cell.colspan && cell.colspan > 1 ? cell.colspan : undefined}
                      className="border border-border align-middle"
                      style={preset ? { background: preset.bg, color: preset.fg } : undefined}
                    >
                      <input
                        value={cell.v}
                        onChange={(e) => onCell(ri, ci, e.target.value)}
                        className={`w-full bg-transparent px-2 py-1.5 text-xs outline-none focus:bg-[var(--accent-soft)] ${
                          cell.align === "center" ? "text-center" : cell.align === "right" ? "text-right" : ""
                        } ${cell.bold ? "font-semibold" : ""}`}
                        style={{ color: cell.font_color ? fontColor(cell.font_color) : preset?.fg }}
                      />
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function shouldShowParam(key: string, params: Record<string, string>) {
  const configType = (params.config_type ?? "").toLowerCase();
  const isVm = configType === "vm";
  const isAppliance = configType === "appliance";
  const vmPhysicalNodes = vmPhysicalNodesValue(params);
  const isSingleVmNode = vmPhysicalNodes === "1개";
  const isMultiVmNode = vmPhysicalNodes === "2개 이상";

  if (key === "system_name") {
    return false;
  }
  if (key.startsWith("appliance_") || key === "drive_type" || key === "drives" || key === "cod_percent") {
    return isAppliance;
  }
  if (key === "vm_physical_nodes") {
    return isVm;
  }
  if (key === "vm_physical_core") {
    return isVm && isMultiVmNode;
  }
  if (
    key === "vm_pcore_per_vm" ||
    key === "vm_memory_gb_per_vm" ||
    key === "vm_pdisk_gb_per_vm" ||
    key === "vm_luns_per_vm"
  ) {
    return isVm && isSingleVmNode;
  }
  if (key === "vm_count" || key === "vm_pdisk_gb") {
    return isVm && isMultiVmNode;
  }
  return true;
}

function paramValue(key: string, params: Record<string, string>) {
  if (key === "tier") return params[key] ?? "Advanced Tier";
  if (key === "appliance_nodes") return params[key] ?? "2";
  if (key === "cod_percent") return params[key] ?? "60";
  if (key === "vm_physical_nodes") return vmPhysicalNodesValue(params);
  if (key === "vm_count") return params[key] ?? "9";
  if (key === "vm_physical_core") return params[key] ?? (params.vm_physical_nodes === "2개 이상" ? "26" : "12");
  if (key === "vm_pcore_per_vm") return params[key] ?? "6";
  if (key === "vm_memory_gb_per_vm") return params[key] ?? "128";
  if (key === "vm_pdisk_gb_per_vm") return params[key] ?? "100";
  if (key === "vm_luns_per_vm") return params[key] ?? "6";
  return params[key] ?? "";
}

function buildGenerateParams(params: Record<string, string>) {
  const next = { ...params };
  if (!next.tier) next.tier = "Advanced Tier";
  if (next.config_type === "VM") {
    if (!next.vm_physical_nodes) next.vm_physical_nodes = "1개";
    if (next.vm_physical_nodes === "1개") {
      if (!next.vm_pcore_per_vm) next.vm_pcore_per_vm = "6";
      if (!next.vm_memory_gb_per_vm) next.vm_memory_gb_per_vm = "128";
      if (!next.vm_pdisk_gb_per_vm) next.vm_pdisk_gb_per_vm = "100";
      if (!next.vm_luns_per_vm) next.vm_luns_per_vm = "6";
    } else {
      if (!next.vm_physical_core) next.vm_physical_core = "26";
      if (!next.vm_count) next.vm_count = "9";
    }
  }
  if (next.config_type === "Appliance") {
    if (!next.appliance_nodes) next.appliance_nodes = "2";
    if (!next.cod_percent) next.cod_percent = "60";
  }
  next.tcore = String(calculatedTCore(next));
  if (!next.system_name) {
    next.system_name = autoSystemName(next);
  }
  return next;
}

function autoSystemName(params: Record<string, string>) {
  const customer = params.customer?.trim();
  const configType = params.config_type?.trim();
  const tcore = String(calculatedTCore(params));
  const parts = [customer, configType, tcore ? `${tcore}TCore` : ""].filter(Boolean);
  return parts.length ? `${parts.join(" ")} 구성` : "";
}

function calculatedTCore(params: Record<string, string>) {
  if (params.config_type === "VM") {
    if (vmPhysicalNodesValue(params) === "1개") {
      const pcorePerVm = parsePositiveNumber(params.vm_pcore_per_vm, 6);
      return Math.floor(pcorePerVm * 2 * 0.3);
    }
    const physicalCore = parsePositiveNumber(params.vm_physical_core, params.vm_physical_nodes === "2개 이상" ? 26 : 12);
    const vmCount = parsePositiveNumber(params.vm_count, params.vm_physical_nodes === "2개 이상" ? 9 : 1);
    return Math.floor(physicalCore * vmCount * 0.3);
  }
  if (params.config_type === "Appliance") {
    const nodes = parsePositiveNumber(params.appliance_nodes, 2);
    const codPercent = parsePositiveNumber(params.cod_percent, 60);
    const activeCores = (nodes / 2) * 96 * (codPercent / 100);
    return Math.floor(activeCores * 0.375);
  }
  return 0;
}

function vmPhysicalNodesValue(params: Record<string, string>) {
  return params.vm_physical_nodes ?? (params.config_type === "VM" ? "1개" : "");
}

function parsePositiveNumber(value: string | undefined, fallback: number) {
  const parsed = Number(String(value ?? "").replace("%", "").trim());
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

function fontColor(value: string) {
  const key = value.trim().toLowerCase();
  return FONT_HEX[key] ?? value;
}

function BomEditor({
  table,
  onCell,
  onGroup,
}: {
  table: BomTable;
  onCell: (g: number, r: number, f: "pn" | "desc", v: string) => void;
  onGroup: (g: number, f: "label" | "qty", v: string) => void;
}) {
  return (
    <div className="card overflow-hidden">
      <div className="border-b border-border px-4 py-2.5 text-sm font-semibold">{table.title}</div>
      <table className="w-full border-collapse text-xs">
        <thead>
          <tr className="bg-[#2E75B6] text-white">
            {table.columns.map((c) => (
              <th key={c} className="border border-[#1f5a91] px-2 py-1.5 font-semibold">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.groups.map((g, gi) =>
            g.rows.map((row, ri) => (
              <tr key={`${gi}-${ri}`} className="border-b border-border">
                {ri === 0 && (
                  <td
                    rowSpan={g.rows.length}
                    className="border border-border bg-surface-2 text-center align-middle"
                  >
                    <input
                      value={g.label}
                      onChange={(e) => onGroup(gi, "label", e.target.value)}
                      className={`${cellCls} text-center font-medium`}
                    />
                  </td>
                )}
                <td className="border border-border">
                  <input value={row.pn} onChange={(e) => onCell(gi, ri, "pn", e.target.value)} className={`${cellCls} text-center`} />
                </td>
                <td className="border border-border" style={row.highlight ? { background: "#F8CBAD33" } : undefined}>
                  <input value={row.desc} onChange={(e) => onCell(gi, ri, "desc", e.target.value)} className={cellCls} />
                </td>
                {ri === 0 && (
                  <td rowSpan={g.rows.length} className="border border-border text-center align-middle">
                    <input
                      value={g.qty}
                      onChange={(e) => onGroup(gi, "qty", e.target.value)}
                      className={`${cellCls} text-center font-semibold`}
                    />
                  </td>
                )}
              </tr>
            )),
          )}
        </tbody>
      </table>
    </div>
  );
}

function MatrixEditor({
  matrix,
  onValue,
  onConfig,
}: {
  matrix: Matrix;
  onValue: (ci: number, metric: string, v: string) => void;
  onConfig: (ci: number, f: "title" | "tier", v: string) => void;
}) {
  return (
    <div className="card overflow-hidden">
      <div className="border-b border-border px-4 py-2.5 text-sm font-semibold">{matrix.title}</div>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-xs">
          <thead>
            <tr>
              <th className="border border-border bg-[#B4C6E7] px-2 py-1.5 text-left text-[#14161c]">
                {matrix.axis_label}
              </th>
              {matrix.configs.map((c, ci) => (
                <th key={ci} className="border border-[#8a4a05] bg-[#B45F06] px-1">
                  <input
                    value={c.title}
                    onChange={(e) => onConfig(ci, "title", e.target.value)}
                    className={`${cellCls} text-center font-semibold text-white placeholder:text-white/60`}
                  />
                </th>
              ))}
            </tr>
            <tr>
              <td className="border border-border bg-surface-2" />
              {matrix.configs.map((c, ci) => (
                <td key={ci} className="border border-border bg-[#D9D9D933]">
                  <input value={c.tier} onChange={(e) => onConfig(ci, "tier", e.target.value)} className={`${cellCls} text-center`} />
                </td>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.metrics.map((metric) => (
              <tr key={metric}>
                <td className="border border-[#3f6a6b] bg-[#548687] px-2 py-1.5 font-medium text-white">
                  {metric}
                </td>
                {matrix.configs.map((c, ci) => (
                  <td
                    key={ci}
                    className="border border-border"
                    style={c.highlight.includes(metric) ? { background: "#C9C20033" } : undefined}
                  >
                    <input
                      value={c.values[metric] ?? ""}
                      onChange={(e) => onValue(ci, metric, e.target.value)}
                      className={cellCls}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
