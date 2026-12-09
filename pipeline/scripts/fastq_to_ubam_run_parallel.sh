#!/usr/bin/env bash
# fastq -> uBAM 변환을 샘플별로 병렬 실행한다.
set -euo pipefail

# ── 환경에 맞게 고칠 것 ────────────────────────────────────────────
CROMWELL_JAR="${CROMWELL_JAR:?CROMWELL_JAR 에 cromwell jar 경로를 지정할 것 (예: \$HOME/tools/cromwell-84.jar)}"
WDL_PATH="${WDL_PATH:-../wdl-fastq-to-ubam/paired-fastq-to-unmapped-bam.wdl}"
JSON_DIR="${JSON_DIR:-input_jsons}"
OUTPUT_DIR="${OUTPUT_DIR:-ubam}"
JOBS="${JOBS:-4}"          # CPU/디스크 여유에 맞게. 과하게 올리면 IO 로 죽는다
XMX="${XMX:-4g}"
# ──────────────────────────────────────────────────────────────────

# Cromwell 이 JDK 9+ 에서 SSL 관련 모듈 접근으로 실패하는 경우가 있어 add-opens 를 붙인다.
JAVA_OPTS="--add-opens=java.base/sun.security.util=ALL-UNNAMED \
--add-opens=java.base/sun.security.x509=ALL-UNNAMED \
-Xmx${XMX}"

mkdir -p "${OUTPUT_DIR}" logs_parallel

# input json 이 없으면 먼저 생성
if ! compgen -G "${JSON_DIR}/input_*.json" > /dev/null; then
  echo "input json 이 없어 먼저 생성한다."
  ./fastq_to_ubam_make_input_jsons.sh
fi

parallel -j "${JOBS}" --eta \
  "echo 'Running {}'; java ${JAVA_OPTS} -jar '${CROMWELL_JAR}' run '${WDL_PATH}' -i {}" \
  ::: "${JSON_DIR}"/input_*.json \
  2>&1 | tee logs_parallel/parallel_run.log

# cromwell 산출물 수거
find ./cromwell-executions -name "*.unmapped.bam" -exec cp -n {} "${OUTPUT_DIR}/" \;
find ./cromwell-executions -name "*.ubam.list"    -exec cp -n {} "${OUTPUT_DIR}/" \;

echo "완료. uBAM: ${OUTPUT_DIR}/"
