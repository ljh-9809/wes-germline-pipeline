# 재현 지시서 (Claude 용)

이 레포는 **germline WES variant calling** 파이프라인의 실사용 구성이다. 새 코호트(예: HCC germline WES)에 같은 분석을 돌릴 때 이 문서를 따른다.

버전·도구표는 [`README.md`](README.md), 논문용 영문 methods 는 [`METHODS.md`](METHODS.md).

## 전제

- Linux 서버, Docker 실행 권한
- **Cromwell 84** (`cromwell-84.jar`) + Java 8/11
- GNU parallel
- 디스크: 샘플당 WES ~60-100 GB 여유 (cromwell-executions 가 중간 파일을 다 남긴다)
- 레포의 모든 경로는 `$HOME` / `WES_ROOT` / `SAMPLE_NAME` / `COHORT_NAME` 플레이스홀더다. **먼저 치환할 것.**

## Step 0 — reference & resource 내려받기

GRCh38, Broad GATK Resource Bundle v0:

```bash
export WES_ROOT=$HOME/wes
mkdir -p "$WES_ROOT"/{gatk_dir/ref,gatk_dir/contamination_sites,interval_list,fastq}
gsutil -m cp -r gs://gcp-public-data--broad-references/hg38/v0/Homo_sapiens_assembly38.* "$WES_ROOT/gatk_dir/ref/"
gsutil -m cp gs://gcp-public-data--broad-references/hg38/v0/{Mills_and_1000G_gold_standard.indels.hg38.vcf.gz*,Homo_sapiens_assembly38.known_indels.vcf.gz*,hapmap_3.3.hg38.vcf.gz*,1000G_omni2.5.hg38.vcf.gz*,1000G_phase1.snps.high_confidence.hg38.vcf.gz*,Axiom_Exome_Plus.genotypes.all_populations.poly.hg38.vcf.gz*} "$WES_ROOT/gatk_dir/"
gsutil -m cp gs://gcp-public-data--broad-references/hg38/v0/{exome_calling_regions.v1.interval_list,exome_evaluation_regions.v1.interval_list} "$WES_ROOT/gatk_dir/"
```

필요한 파일 전체 목록은 README 5장에 있다. `README.md` 5장 목록과 실제 받은 파일을 **대조해서 빠진 것 보고할 것.**

**capture kit interval list** (`target.interval_list`, `bait.interval_list`, calling interval list)는 공개 번들에 없다. **이 데이터에 실제로 쓴 capture kit** 의 BED 를 제조사(Agilent SureDesign 등)에서 받아 Picard `BedToIntervalList` 로 변환해서 `$WES_ROOT/interval_list/` 에 둔다. kit 이 틀리면 `CollectHsMetrics` on-target rate 가 전부 무의미해지니, **어떤 kit 을 썼는지 모르면 먼저 물어볼 것.** (원 분석은 Agilent SureSelect Human All Exon V6)

## Step 1 — fastq → uBAM

1. fastq 를 `$WES_ROOT/fastq/` 아래에 `<sample>_1.fastq.gz` / `<sample>_2.fastq.gz` 로 둔다. 배치가 여러 개면 하위 디렉토리로 나누고 `PREFIX_WITH_DIRNAME=true` 를 준다.
2. read group 값을 채운다. **`CHANGEME_*` 가 남아 있으면 안 된다** — 모르는 값은 사용자에게 물어볼 것.

   ```bash
   cd pipeline/scripts
   WES_ROOT=/data/wes \
   LIBRARY_NAME=<library> PLATFORM_UNIT=<run_id> SEQUENCING_CENTER=<center> \
   RUN_DATE=2026-01-01T00:00:00+0900 \
   ./fastq_to_ubam_make_input_jsons.sh
   ```
3. 변환 실행 (`CROMWELL_JAR` 필수):

   ```bash
   CROMWELL_JAR=$HOME/tools/cromwell-84.jar JOBS=4 ./fastq_to_ubam_run_parallel.sh
   ```
4. 짝 점검:

   ```bash
   ./fastq_to_ubam_check_samples.py --ubam-dir ubam /data/wes/fastq
   ```
   `uBAM 없음` 목록이 비어 있어야 다음 단계로 간다. 비어 있지 않으면 **그 샘플만 다시 돌리고, 왜 빠졌는지 보고할 것.**

## Step 2 — single-sample (ExomeGermlineSingleSample v3.2.3)

1. `sample_list.txt` 작성: 한 줄에 `<sample_name> <uBAM 절대경로>` (공백 구분).
2. 샘플별 input json 생성. **`BAIT_SET_NAME` 과 interval list 를 쓰는 kit 으로 지정해야 한다:**

   ```bash
   WES_ROOT=/data/wes CPU_CORES=8 \
   TARGET_INTERVALS=/data/wes/interval_list/target.interval_list \
   BAIT_INTERVALS=/data/wes/interval_list/bait.interval_list \
   BAIT_SET_NAME=<kit_name> \
   py generate_json_inputs.py
   ```
3. `cromwell.conf` 의 `root` 와 docker `run-args` 마운트 경로를 환경에 맞게 고친다. **데이터·reference 가 있는 경로가 컨테이너 안에서 같은 절대경로로 보여야 한다** — 안 그러면 WDL 이 파일을 못 찾는다.
4. 실행:

   ```bash
   CROMWELL_BIN=$(which cromwell) JOBS=2 ./run_single_sample.sh
   ```
   `JOBS` 는 코어/디스크 여유 보고 정할 것 — 샘플 하나가 `cpu_cores` 만큼 쓴다. 원 분석은 `JOBS=2`, `CPU_CORES=8`.
5. 각 샘플 산출물: `call-BamToGvcf/VariantCalling/*/call-MergeVCFs/execution/<sample>.g.vcf.gz`

## Step 3 — sample map

`pipeline/wdl/GenerateSampleMap.wdl` 로 생성하거나, 직접 TSV 로 만든다:

```
<sample_name>\t<gvcf 절대경로>
```

샘플명 중복은 JointGenotyping 의 `CheckSamplesUnique` 가 잡지만, 미리 `cut -f1 | sort | uniq -d` 로 확인할 것.

## Step 4 — joint genotyping (JointGenotyping v1.7.2)

1. `pipeline/templates/JointGenotyping.inputs.template.json` 복사 → `COHORT_NAME`, `WES_ROOT` 치환.
2. `pipeline/wdl/JointGenotyping.wdl` 로 Cromwell 실행 (`JointGenotypingTasks.wdl`, `JointVcfFiltering.wdl` 같은 디렉토리에 있어야 import 된다).
3. **샘플 수에 따라 조정할 것:**
   - 샘플 ≤ 50 → `snps_variant_recalibration_threshold`(50) 때문에 single-shot SNP VQSR 경로를 탄다. 그대로 두면 된다.
   - 샘플이 아주 적으면(< 30) VQSR 자체가 수렴 안 할 수 있다. `IndelsVariantRecalibrator.max_gaussians` 를 3 → 2 로 더 낮추거나, VQSR 대신 **hard filtering(`VariantFiltration`) 으로 갈지 사용자에게 물어볼 것.** 임의로 바꾸지 말 것.
   - `gather_vcfs: true` 는 small callset 경로다. 수백 샘플 규모면 `false` 검토.
4. 산출물: `COHORT_NAME.vcf.gz` (VQSR 적용 완료) + `CollectVariantCallingMetrics` 결과 + `CrosscheckFingerprints` 결과.

## Step 5 — annotation

Ensembl **VEP 113**, cache release 113, GRCh38, **default settings**:

```bash
vep --cache --dir_cache <cache> --cache_version 113 --assembly GRCh38 \
    --input_file COHORT_NAME.vcf.gz --output_file COHORT_NAME.vep.vcf.gz \
    --vcf --compress_output bgzip --fork 8
```

## 체크포인트 (각 단계 후 확인)

- `CollectHsMetrics`: on-target rate, mean target coverage — capture kit interval 이 맞는지 여기서 드러난다
- `VerifyBamID` FREEMIX: > 0.05 면 contamination 의심
- `CrosscheckFingerprints`: 샘플 뒤바뀜 확인. **EXPECTED_MISMATCH 나오면 거기서 멈추고 보고할 것**
- `CollectVariantCallingMetrics`: Ti/Tv (WES germline 기준 ~2.0-2.1), dbSNP 비율

## 하지 말 것

- VQSR filter level(`99.7` / `95.0`)·tranche·annotation 목록을 말없이 바꾸지 말 것. 원 분석과 비교 불가능해진다. 바꿔야 할 근거가 있으면 **먼저 알리고 승인받을 것.**
- BQSR 두 단계는 GATK **4.3.0.0**, 나머지는 **4.6.1.0**. WARP 3.2.3 이 그렇게 고정한 것이니 "통일"하지 말 것.
- 중간 산출물(`cromwell-executions/`)을 분석 끝나기 전에 지우지 말 것. 재시작이 불가능해진다.
- 환자 샘플 ID·sample map·VCF 를 이 레포에 커밋하지 말 것.
