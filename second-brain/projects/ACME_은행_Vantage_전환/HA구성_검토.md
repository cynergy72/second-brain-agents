# ACME 은행 Vantage HA 구성 검토 (v2 갱신)

운영 환경은 DB 노드 3대 + 관리 노드 1대로 확장한다 (기존 2대에서 증설).
Active/Active 구성으로 변경하고, RTO 30분 이내를 목표로 한다. 백업은 NAS 100TB로 증설.
