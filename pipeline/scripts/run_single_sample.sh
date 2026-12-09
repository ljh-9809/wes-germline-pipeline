#!/usr/bin/env bash
# ExomeGermlineSingleSample 을 샘플별 input json 마다 병렬 실행한다.
set -euo pipefail

# ── 환경에 맞게 고칠 것 ────────────────────────────────────────────
CROMWELL_BIN="${CROMWELL_BIN:?CROMWELL_BIN 에 cromwell 실행 경로를 지정할 것}"
WDL="${WDL:-../wdl-single-sample/pipelines/broad/dna_seq/germline/single_sample/exome/ExomeGermlineSingleSample.wdl}"
JSON_DIR="${JSON_DIR:-json_inputs}"
CROMWELL_CONFIG="${CROMWELL_CONFIG:-./cromwell.conf}"
JOBS="${JOBS:-2}"   # 샘플 하나가 코어를 여러 개 쓴다. 과하게 올리지 말 것
# ──────────────────────────────────────────────────────────────────

LOG_DIR="logs/$(date +%Y%m%d)"
mkdir -p "${LOG_DIR}"

ls -1 "${JSON_DIR}"/*.json | sort -V | parallel -j "${JOBS}" \
  "echo '실행 시작: {/.}'; '${CROMWELL_BIN}' submit '${WDL}' --inputs {} --config '${CROMWELL_CONFIG}'" \
  2>&1 | tee "${LOG_DIR}/submit.log"

echo "제출 완료. 로그: ${LOG_DIR}/submit.log"
