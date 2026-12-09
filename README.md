# WES Germline Variant Calling — Methods & Pipeline Versions

GATK Best Practices 기반 **Broad WARP WDL** germline WES 파이프라인. 실제 WES 코호트 분석에 쓴 구성을 **다른 데이터에도 그대로 재사용할 수 있게** 정리한 것. 코호트·capture kit·경로에 의존하는 값은 모두 플레이스홀더(`WES_ROOT`, `SAMPLE_NAME`, `COHORT_NAME`, `CHANGEME_*`)로 빼놨다.

새 코호트(예: HCC germline WES)에 같은 분석을 재현하려면 [`CLAUDE.md`](CLAUDE.md) 를 Claude Code / Claude 에 먹이면 된다. 논문용 영문 methods 문단은 [`METHODS.md`](METHODS.md).

---

## 다른 데이터에 쓸 때 반드시 바꿀 것

| 값 | 어디서 | 비고 |
|---|---|---|
| `WES_ROOT` | 환경변수 | reference·interval list·fastq 가 있는 루트 |
| `LIBRARY_NAME`, `PLATFORM_UNIT`, `SEQUENCING_CENTER`, `RUN_DATE` | 환경변수 | read group 메타데이터. `CHANGEME_*` 남으면 안 됨 |
| `TARGET_INTERVALS`, `BAIT_INTERVALS`, `BAIT_SET_NAME` | 환경변수 | **쓰는 capture kit 것으로**. 틀리면 HsMetrics 가 무의미 |
| `cromwell.conf` 의 `root` / docker `run-args` | 파일 | 데이터 경로가 컨테이너 안에서 같은 절대경로로 보여야 함 |
| `COHORT_NAME` | JointGenotyping input json | 콜셋 이름 |
| `JOBS`, `CPU_CORES` | 환경변수 | 서버 코어·디스크에 맞게 |

스크립트는 전부 환경변수로 덮어쓸 수 있게 해놨으니 파일을 고칠 필요는 거의 없다. 절차는 [`CLAUDE.md`](CLAUDE.md).

---

## 0. 한눈에

| 단계 | 파이프라인 | 버전 | 엔진 |
|---|---|---|---|
| Single-sample 전처리 + GVCF | `ExomeGermlineSingleSample` (WARP) | **3.2.3** | Cromwell (WDL 1.0) |
| Multi-sample joint genotyping | `JointGenotyping` (WARP) | **1.7.2** | Cromwell (WDL 1.0) |
| Sample map 생성 | `generate-sample-map` (GATK utility WDL) | — | Cromwell |
| Annotation | Ensembl VEP | **113** (cache 113, GRCh38) | native |

- WARP release: **2024-11-04** (`pipeline/warp_pipeline_versions.txt` 가 그 release 의 버전표 원본). WDL 출처·라이선스는 [`NOTICE.md`](NOTICE.md)
- Reference: **GRCh38 / hg38**, Broad GATK Resource Bundle **v0** (`gs://gcp-public-data--broad-references/hg38/v0`)
- Exome capture: **Agilent SureSelect Human All Exon V6**
- 컨테이너: Docker / Singularity (아래 이미지 태그 그대로)
- 실행 환경: **Cromwell 84** (`cromwell-84.jar`, Local backend + Docker), GNU parallel 20210822 (`-j 2`), `cpu_cores: 8`

---

## 1. Library prep & sequencing (원 분석 조건)

이 파이프라인을 처음 돌린 데이터의 실험 조건. **다른 데이터라면 여기에 맞춰 capture kit interval list 와 read group 값을 바꿔야 한다.**

| 항목 | 내용 |
|---|---|
| Sample | 말초혈(peripheral blood) gDNA, informed consent 취득 |
| Library kit | Agilent **SureSelectXT Library Prep Kit** |
| Capture | Agilent SureSelect Human All Exon **V6** |
| Platform | Illumina **NovaSeq**, paired-end |

---

## 1-1. fastq → uBAM (`ConvertPairedFastQsToUnmappedBamWf`)

WARP 본 파이프라인에 들어가기 전, Broad `seq-format-conversion` 의 `paired-fastq-to-unmapped-bam.wdl` 로 fastq 쌍을 uBAM 으로 변환한다. (`pipeline/wdl-fastq-to-ubam/`)

| Read group 메타데이터 | 설정값 (환경에 맞게 채울 것) |
|---|---|
| `library_name` | `CHANGEME_library` (원 분석은 `sureselect`) |
| `platform_unit` | `CHANGEME_platform_unit` (시퀀싱 run/center 식별자) |
| `platform_name` | `illumina` |
| `sequencing_center` | `CHANGEME_center` |
| `make_fofn` | `true` |
| `disk_multiplier` / `machine_cpu` | `2.5` / 환경에 맞게 (원 분석 `40`) |

> ⚠️ 원 분석에서는 이 단계만 docker 태그가 `broadinstitute/gatk:latest` 였다. 실행 시점(2025-02)의 `latest` 가 **GATK 4.6.1.0** 이라 methods 에는 4.6.1.0 으로 적었다. 이 레포의 스크립트는 **`broadinstitute/gatk:4.6.1.0` 으로 고정**해뒀다 — `latest` 로 되돌리지 말 것.

입력 json 은 `pipeline/scripts/fastq_to_ubam_make_input_jsons.sh` 가 fastq 디렉토리를 스캔해서 샘플별로 자동 생성한다 (`*_1.fastq.gz` / `*_2.fastq.gz` 페어 기준). read group 값과 경로는 모두 환경변수로 덮어쓸 수 있다.

---

## 2. Single-sample: `ExomeGermlineSingleSample` v3.2.3

fastq → uBAM → aligned/recalibrated BAM(CRAM) → GVCF.

| # | 단계 | 도구 | 버전 | Docker image |
|---|---|---|---|---|
| 1 | fastq → uBAM | GATK `FastqToSam` | 4.6.1.0 | `us.gcr.io/broad-gatk/gatk:4.6.1.0` |
| 2 | contamination resource 생성 | `bedtools` | 2.27.1 | `us.gcr.io/broad-gotc-prod/bedtools:2.27.1` |
| 3 | uBAM QC | Picard `CollectQualityYieldMetrics` | 2.26.10 | `us.gcr.io/broad-gotc-prod/picard-cloud:2.26.10` |
| 4 | alignment | **BWA-MEM** | 0.7.15 | `us.gcr.io/broad-gotc-prod/samtools-picard-bwa:1.0.2-0.7.15-2.26.10-1643840748` |
| 5 | uBAM metadata 병합 | Picard `MergeBamAlignment` | 2.26.10 | 위와 동일 |
| 6 | read-group QC | Picard `CollectMultipleMetrics` | 2.26.10 | `picard-cloud:2.26.10` |
| 7 | duplicate marking | Picard `MarkDuplicates` (queryname-sorted 가정) | 2.26.10 | `picard-cloud:2.26.10` |
| 8 | coordinate sort | Picard `SortSam` | 2.26.10 | `picard-cloud:2.26.10` |
| 9 | contamination 추정 | **VerifyBamID** | 1.0.1 | `us.gcr.io/broad-gotc-prod/verify-bam-id:1.0.1-c1cba76e...-1639071840` |
| 10 | BQSR 모델 | GATK `BaseRecalibrator` | **4.3.0.0** | `us.gcr.io/broad-gatk/gatk:4.3.0.0` |
| 11 | BQSR 적용 | GATK `ApplyBQSR` | **4.3.0.0** | `us.gcr.io/broad-gatk/gatk:4.3.0.0` |
| 12 | shard 병합 | Picard `GatherBamFiles` | 2.26.10 | `picard-cloud:2.26.10` |
| 13 | capture 효율 | Picard `CollectHsMetrics` | 2.26.10 | `picard-cloud:2.26.10` |
| 14 | BAM → CRAM | `samtools view` | 1.11 | `us.gcr.io/broad-gotc-prod/samtools:1.0.0-1.11-1624651616` |
| 15 | 파일 검증 | Picard `ValidateSamFile` | 2.26.10 | `picard-cloud:2.26.10` |
| 16 | GVCF calling | GATK `HaplotypeCaller` (GVCF mode, default annotations) | 4.6.1.0 | `gatk:4.6.1.0` |
| 17 | interval 분할(병렬) | Picard `IntervalListTools` | 2.26.10 | `us.gcr.io/broad-gotc-prod/picard-python:1.0.0-2.26.10-1663951039` |
| 18 | GVCF 병합 | Picard `MergeVcfs` | 2.26.10 | `picard-cloud:2.26.10` |
| 19 | reblocking | GATK `ReblockGVCF` | 4.6.1.0 | `gatk:4.6.1.0` |
| 20 | GVCF 검증 | GATK `ValidateVariants` | 4.6.1.0 | `gatk:4.6.1.0` |
| 21 | variant metrics | Picard `CollectVariantCallingMetrics` | 2.26.10 | `picard-cloud:2.26.10` |

**scatter 설정 (실사용값)**

```json
"ExomeGermlineSingleSample.scatter_settings": {
  "haplotype_scatter_count": 3,
  "break_bands_at_multiples_of": 0
}
```

**끈 옵션 (실사용값)** — GC bias metrics 2개 off, contamination sanity check off:

```json
"ExomeGermlineSingleSample.AggregatedBamQC.CollectReadgroupBamQualityMetrics.collect_gc_bias_metrics": false,
"ExomeGermlineSingleSample.AggregatedBamQC.CollectAggregationMetrics.collect_gc_bias_metrics": false,
"ExomeGermlineSingleSample.UnmappedBamToAlignedBam.CheckContamination.disable_sanity_check": true
```

---

## 3. Multi-sample: `JointGenotyping` v1.7.2

| # | 단계 | 도구 | 버전 |
|---|---|---|---|
| 1 | sample map 생성 | `generate-sample-map` (GATK utility WDL) | — |
| 2 | 샘플명 중복 검사 | `CheckSamplesUnique` task | — |
| 3 | interval 분할 | GATK `SplitIntervals` | 4.6.1.0 |
| 4 | GenomicsDB import | GATK `GenomicsDBImport` | 4.6.1.0 |
| 5 | joint genotyping | GATK `GenotypeGVCFs` | 4.6.1.0 |
| 6 | 1차 필터 | GATK `VariantFiltration` | 4.6.1.0 |
| 7 | sites-only VCF | GATK `MakeSitesOnlyVcf` | 4.6.1.0 |
| 8 | VCF 병합 | GATK `GatherVcfsCloud` | 4.6.1.0 |
| 9 | VQSR 모델 (SNP/INDEL) | GATK `VariantRecalibrator` | 4.6.1.0 |
| 10 | VQSR 적용 (SNP/INDEL) | GATK `ApplyVQSR` | 4.6.1.0 |
| 11 | 최종 VCF 병합 (small callset) | GATK `GatherVcfsCloud` | 4.6.1.0 |
| 12 | 콜셋 QC | Picard `CollectVariantCallingMetrics` | 2.26.10 |
| 13 | 샘플 일치성 검증 | GATK `CrosscheckFingerprints` | 4.6.1.0 |

> `generate-sample-map` 는 https://github.com/gatk-workflows/utility-wdls 에서 가져온 것. 이 레포에는 실사용 사본이 `pipeline/wdl/GenerateSampleMap.wdl` 로 들어있다.

---

### 실사용 입력값 (VQSR 등)

전체는 [`pipeline/templates/JointGenotyping.inputs.template.json`](pipeline/templates/JointGenotyping.inputs.template.json). 핵심만:

| 입력 | 값 |
|---|---|
| `vqsr_snp_filter_level` | **99.7** |
| `vqsr_indel_filter_level` | **95.0** |
| `snp_recalibration_annotation_values` | `AS_QD, AS_MQRankSum, AS_ReadPosRankSum, AS_FS, AS_MQ, AS_SOR` |
| `indel_recalibration_annotation_values` | `AS_FS, AS_ReadPosRankSum, AS_MQRankSum, AS_QD, AS_SOR` |
| `snp_recalibration_tranche_values` | 13 tranches (`100.0, 99.95, 99.9, …`) |
| `indel_recalibration_tranche_values` | 14 tranches |
| `snp_vqsr_downsampleFactor` | 1 |
| `snps_variant_recalibration_threshold` | 50 (샘플 수 ≤ 50 이면 single-shot SNP VQSR) |
| `IndelsVariantRecalibrator.max_gaussians` | **3** (exome 소규모 콜셋이라 낮춤) |
| `gather_vcfs` | `true` (small callset 경로) |
| `unpadded_intervals_file` | capture kit 의 calling interval list |
| `eval_interval_list` | `exome_evaluation_regions.v1.interval_list` |

VQSR training/truth resource:

```
hapmap_3.3.hg38.vcf.gz
1000G_omni2.5.hg38.vcf.gz
1000G_phase1.snps.high_confidence.hg38.vcf.gz
Mills_and_1000G_gold_standard.indels.hg38.vcf.gz
Axiom_Exome_Plus.genotypes.all_populations.poly.hg38.vcf.gz
```

## 4. Annotation

| 도구 | 버전 | 설정 |
|---|---|---|
| Ensembl **VEP** | **113** | cache release 113, GRCh38, **default settings** |

---

## 5. Reference & resource files

GRCh38, Broad GATK Resource Bundle **v0** (`gs://gcp-public-data--broad-references/hg38/v0`, UCSC build 38).

```
Homo_sapiens_assembly38.fasta  (+ .dict .fai .64.{alt,sa,amb,bwt,ann,pac})
Homo_sapiens_assembly38.dbsnp138.vcf (+ .idx)
Homo_sapiens_assembly38.known_indels.vcf.gz (+ .tbi)
Mills_and_1000G_gold_standard.indels.hg38.vcf.gz (+ .tbi)
Homo_sapiens_assembly38.haplotype_database.txt      # CrosscheckFingerprints
1000g.phase3.100k.b38.vcf.gz.dat.{UD,bed,mu}        # VerifyBamID
Axiom_Exome_Plus.genotypes.all_populations.poly.hg38.vcf.gz (+ .tbi)  # VQSR
exome_calling_regions.v1.interval_list
exome_evaluation_regions.v1.interval_list
target.interval_list                 # capture kit — 쓰는 kit 의 BED 에서 생성 (원 분석: Agilent SureSelect V6)
bait.interval_list
```

---

## 6. 레포 구조

```
README.md                      ← 이 문서 (methods + 버전 한 장)
METHODS.md                     ← 논문용 영문 methods 문단
NOTICE.md                      ← WDL 출처·라이선스 (Broad, BSD-3-Clause)
CLAUDE.md                      ← 새 데이터에 재현시키는 지시서
docs/                          ← 단계별 상세 문서 (한글)
  WES_METHODS_SUMMARY.md
  WES_Methods_Tools_In_Order.md
  WES_Pipeline_Step_by_Step.md
  WES_Pipeline_Flowchart.md
  WES_Methods_Fact_Check.md
  methods_tools_checklist.txt  ← methods 에 적힌 32개 도구 체크리스트
pipeline/
  warp_pipeline_versions.txt   ← WARP 2024-11-04 release 버전표 원본
  wdl-fastq-to-ubam/           ← paired-fastq-to-unmapped-bam.wdl (전처리 입구)
  wdl-single-sample/           ← ExomeGermlineSingleSample v3.2.3 실사용 WDL 일체
  wdl/                         ← JointGenotyping v1.7.2 / JointVcfFiltering / GenerateSampleMap
  templates/
    ExomeGermlineSingleSample.inputs.template.json   ← 실사용 input json (경로 치환본)
    JointGenotyping.inputs.template.json             ← joint calling input json (VQSR 설정 포함)
  scripts/
    fastq_to_ubam_make_input_jsons.sh  ← fastq 스캔 → uBAM input json 생성
    fastq_to_ubam_run_parallel.sh      ← uBAM 변환 병렬 실행
    fastq_to_ubam_check_samples.py         ← fastq/uBAM 짝 누락 점검
    generate_json_inputs.py    ← 샘플별 ExomeGermlineSingleSample input json 생성
    run_single_sample.sh       ← 샘플별 Cromwell 제출 (병렬)
    cromwell.conf
```

---

## 7. 주의

- WDL 은 Broad WARP / GATK workflows 원본(BSD-3-Clause) 의 **실사용 사본**이다. 최신판은 https://github.com/broadinstitute/warp 에서.
- 환자 샘플 ID·실제 sample map·GVCF 목록은 **의도적으로 제외**했다. `pipeline/templates/` 의 경로는 `WES_ROOT` / `SAMPLE_NAME` 플레이스홀더로 바꿔놨으니 각자 환경에 맞게 치환해서 쓸 것.
- BQSR 두 단계(`BaseRecalibrator`, `ApplyBQSR`)만 GATK **4.3.0.0**, 나머지 GATK 단계는 **4.6.1.0** 이다. WARP 3.2.3 이 그렇게 고정해놨다 — 오타 아님.
