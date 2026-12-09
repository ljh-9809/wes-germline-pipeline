#!/usr/bin/env bash
# paired fastq -> uBAM 변환용 Cromwell input json 을 샘플별로 생성한다.
# fastq 명명 규칙: <sample>_1.fastq.gz / <sample>_2.fastq.gz
set -euo pipefail

# ── 환경에 맞게 고칠 것 ────────────────────────────────────────────
WES_ROOT="${WES_ROOT:-$HOME/wes}"
# fastq 디렉토리 (여러 배치를 한 번에 돌릴 수 있다)
FASTQ_DIRS=("${WES_ROOT}/fastq")
OUT_DIR="${OUT_DIR:-input_jsons}"
# 디렉토리명을 샘플명 접두어로 붙일지 (배치가 여러 개면 true 권장)
PREFIX_WITH_DIRNAME="${PREFIX_WITH_DIRNAME:-false}"

# Read group 메타데이터 — 시퀀싱 정보에 맞게 채울 것
LIBRARY_NAME="${LIBRARY_NAME:-CHANGEME_library}"      # 예: sureselect
PLATFORM_UNIT="${PLATFORM_UNIT:-CHANGEME_platform_unit}"
RUN_DATE="${RUN_DATE:-1970-01-01T00:00:00+0000}"      # ISO8601
PLATFORM_NAME="${PLATFORM_NAME:-illumina}"
SEQUENCING_CENTER="${SEQUENCING_CENTER:-CHANGEME_center}"

# GATK 버전은 반드시 고정할 것 (latest 쓰면 재현 안 된다)
GATK_DOCKER="${GATK_DOCKER:-broadinstitute/gatk:4.6.1.0}"
DISK_MULTIPLIER="${DISK_MULTIPLIER:-2.5}"
MACHINE_CPU="${MACHINE_CPU:-8}"
# ──────────────────────────────────────────────────────────────────

mkdir -p "${OUT_DIR}"
count=0

for DIR in "${FASTQ_DIRS[@]}"; do
  echo "스캔: ${DIR}"
  shopt -s nullglob
  for fq1 in "${DIR}"/*_1.fastq.gz; do
    sample="$(basename "${fq1}" _1.fastq.gz)"
    fq2="${DIR}/${sample}_2.fastq.gz"
    if [ ! -f "${fq2}" ]; then
      echo "  건너뜀 (R2 없음): ${sample}" >&2
      continue
    fi

    name="${sample}"
    if [ "${PREFIX_WITH_DIRNAME}" = "true" ]; then
      name="$(basename "${DIR}")_${sample}"
    fi

    cat > "${OUT_DIR}/input_${name}.json" <<JSON
{
  "ConvertPairedFastQsToUnmappedBamWf.readgroup_name": "${name}",
  "ConvertPairedFastQsToUnmappedBamWf.sample_name": "${name}",
  "ConvertPairedFastQsToUnmappedBamWf.fastq_1": "${fq1}",
  "ConvertPairedFastQsToUnmappedBamWf.fastq_2": "${fq2}",
  "ConvertPairedFastQsToUnmappedBamWf.library_name": "${LIBRARY_NAME}",
  "ConvertPairedFastQsToUnmappedBamWf.platform_unit": "${PLATFORM_UNIT}",
  "ConvertPairedFastQsToUnmappedBamWf.run_date": "${RUN_DATE}",
  "ConvertPairedFastQsToUnmappedBamWf.platform_name": "${PLATFORM_NAME}",
  "ConvertPairedFastQsToUnmappedBamWf.sequencing_center": "${SEQUENCING_CENTER}",
  "ConvertPairedFastQsToUnmappedBamWf.make_fofn": true,
  "ConvertPairedFastQsToUnmappedBamWf.gatk_docker": "${GATK_DOCKER}",
  "ConvertPairedFastQsToUnmappedBamWf.disk_multiplier": ${DISK_MULTIPLIER},
  "ConvertPairedFastQsToUnmappedBamWf.machine_cpu": ${MACHINE_CPU}
}
JSON
    count=$((count + 1))
  done
  shopt -u nullglob
done

echo "input json ${count}개 생성: ${OUT_DIR}/"
