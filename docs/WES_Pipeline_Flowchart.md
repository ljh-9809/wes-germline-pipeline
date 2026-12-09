# WES 분석 파이프라인 흐름도

## 🎯 전체 개요

```
┌─────────────────────────────────────────────────────────────────┐
│                    WES Analysis Pipeline                        │
│                         172 Samples                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
        ┌────────────────────────────────────────┐
        │  Part 1: Single Sample Processing     │
        │         (각 샘플 독립 처리)             │
        │           × 172 회 반복                │
        └────────────────────────────────────────┘
                              │
                              ▼
        ┌────────────────────────────────────────┐
        │         172개 GVCF 파일                │
        └────────────────────────────────────────┘
                              │
                              ▼
        ┌────────────────────────────────────────┐
        │    Part 2: Joint Genotyping            │
        │    (모든 샘플을 함께 분석)              │
        └────────────────────────────────────────┘
                              │
                              ▼
        ┌────────────────────────────────────────┐
        │      1개 최종 VCF 파일                 │
        │    (172 samples, all variants)        │
        └────────────────────────────────────────┘
                              │
                              ▼
        ┌────────────────────────────────────────┐
        │  Part 3: Annotation (Optional)         │
        └────────────────────────────────────────┘
                              │
                              ▼
        ┌────────────────────────────────────────┐
        │      Annotated VCF (분석 준비)         │
        └────────────────────────────────────────┘
```

---

## 📋 Part 1: Single Sample Processing (개별 샘플 처리)

### 1️⃣ Pre-Alignment (정렬 전 준비)

```
┌──────────────┐
│ FASTQ Files  │  (시퀀싱 원시 데이터)
│  Read1.fastq │
│  Read2.fastq │
└──────┬───────┘
       │
       │ ① GATK FastqToSam v4.6.1.0
       ▼
┌──────────────┐
│ unmapped BAM │  (uBAM)
│   (uBAM)     │
└──────┬───────┘
       │
       │ ② bedtools v2.27.1
       │    (Contamination resources 준비)
       │
       │ ③ Picard CollectQualityYieldMetrics v2.26.10
       │    (사전 QC)
       │
       ▼
```

### 2️⃣ Alignment (정렬)

```
┌──────────────────────────────────────────────────┐
│  GRCh38 Reference Genome                        │
│  (Broad GATK Resource Bundle v0)                │
└────────────────┬─────────────────────────────────┘
                 │
┌────────────────┤
│  unmapped BAM  │
└────────┬───────┘
         │
         │ ④ BWA-MEM v0.7.15
         │    (Alignment to GRCh38)
         ▼
┌──────────────────┐
│  aligned BAM     │  (unsorted)
│  (위치 정보 있음) │
└────────┬─────────┘
         │
         │ ⑤ Picard MergeBamAlignment v2.26.10
         │    (메타데이터 병합)
         ▼
┌──────────────────┐
│ aligned BAM      │  (with metadata)
└────────┬─────────┘
         │
         │ ⑥ Picard CollectMultipleMetrics v2.26.10
         │    (정렬 후 QC)
         │
         ▼
```

### 3️⃣ BAM Processing (BAM 파일 처리)

```
┌─────────────────────┐
│  aligned BAM        │
└──────┬──────────────┘
       │
       │ ⑦ Picard MarkDuplicates v2.26.10
       │    (PCR 중복 표시)
       ▼
┌─────────────────────┐
│ duplicate-marked    │
│       BAM           │
└──────┬──────────────┘
       │
       │ ⑧ Picard SortSam v2.26.10
       │    (좌표 순서로 정렬)
       ▼
┌─────────────────────┐
│    sorted BAM       │
└──────┬──────────────┘
       │
       │ ⑨ VerifyBamID v1.0.1
       │    (Contamination 추정)
       │    → FREEMIX score
       │
       ▼
```

### 4️⃣ Base Quality Score Recalibration (품질 점수 보정)

```
┌─────────────────────────────────────────┐
│  Known Sites (dbSNP, Mills indels)    │
└──────────────┬──────────────────────────┘
               │
┌──────────────┤
│  sorted BAM  │
└──────┬───────┘
       │
       │ ⑩ GATK BaseRecalibrator v4.3.0.0
       │    (에러 패턴 학습)
       ▼
┌─────────────────────┐
│ recalibration table │
└──────┬──────────────┘
       │
       │ ⑪ GATK ApplyBQSR v4.3.0.0
       │    (품질 점수 보정 적용)
       ▼
┌─────────────────────┐
│ recalibrated BAM    │  (여러 조각)
└──────┬──────────────┘
       │
       │ ⑫ Picard GatherBamFiles v2.26.10
       │    (조각들 병합)
       ▼
┌─────────────────────┐
│ final recalibrated  │
│       BAM           │
└──────┬──────────────┘
       │
       │ ⑬ Picard CollectHsMetrics v2.26.10
       │    (Exome QC: coverage, on-target %)
       │
       ▼
```

### 5️⃣ BAM to CRAM (압축 및 저장)

```
┌─────────────────────┐
│ recalibrated BAM    │
└──────┬──────────────┘
       │
       │ ⑭ samtools view v1.11
       │    (BAM → CRAM 압축)
       ▼
┌─────────────────────┐
│      CRAM           │  (보관용, 3배 압축)
└──────┬──────────────┘
       │
       │ ⑮ Picard ValidateSamFile v2.26.10
       │    (파일 검증)
       │
       ▼
```

### 6️⃣ Variant Calling (변이 호출)

```
┌─────────────────────────────────────────┐
│  Exome Target Intervals                │
│  (SureSelect V6 regions)               │
└──────────────┬──────────────────────────┘
               │
               │ ⑯ Picard IntervalListTools
               │    (interval 분할, 병렬 처리용)
               │
┌──────────────┤
│recalibrated  │
│     BAM      │
└──────┬───────┘
       │
       │ ⑰ GATK HaplotypeCaller v4.6.1.0
       │    (GVCF mode)
       │    변이 + 변이 없는 곳도 기록
       ▼
┌─────────────────────┐
│   GVCF pieces       │  (여러 조각)
└──────┬──────────────┘
       │
       │ ⑱ Picard MergeVcfs v2.26.10
       │    (GVCF 조각 병합)
       ▼
┌─────────────────────┐
│   merged GVCF       │
└──────┬──────────────┘
       │
       │ ⑲ GATK ReblockGVCF v4.6.1.0 (optional)
       │    (파일 크기 압축)
       │
       │ ⑳ GATK ValidateVariants v4.6.1.0
       │    (GVCF 검증)
       │
       │ ㉑ Picard CollectVariantCallingMetrics v2.26.10
       │    (GVCF QC)
       │
       ▼
┌─────────────────────────┐
│  Final GVCF             │  ◀── Part 1 최종 결과물
│  (sample1.g.vcf.gz)     │      (샘플당 1개)
└─────────────────────────┘
```

### ✅ Part 1 완료!

```
172개 샘플 각각 처리 완료

sample001.g.vcf.gz  ─┐
sample002.g.vcf.gz  ─┤
sample003.g.vcf.gz  ─┤
       ...          ─┼──→  Part 2로 전달
sample170.g.vcf.gz  ─┤
sample171.g.vcf.gz  ─┤
sample172.g.vcf.gz  ─┘
```

---

## 📋 Part 2: Joint Genotyping (공동 유전자형 결정)

### 1️⃣ Sample Preparation (샘플 준비)

```
┌────────────────────────────────────────┐
│  172 GVCF files                       │
│  (sample001.g.vcf.gz ~ sample172...)  │
└─────────────┬──────────────────────────┘
              │
              │ ㉒ generate-sample-map (GATK utility)
              │    (샘플명 → GVCF 경로 매핑)
              ▼
┌────────────────────────────────────────┐
│  sample_map.txt                       │
│  sample1  /path/to/sample1.g.vcf.gz  │
│  sample2  /path/to/sample2.g.vcf.gz  │
│  ...                                  │
│  sample172 /path/to/sample172.g.vcf.gz│
└─────────────┬──────────────────────────┘
              │
              │ CheckSamplesUnique
              │ (중복 샘플명 확인)
              │
              ▼
```

### 2️⃣ Interval Splitting (병렬 처리 준비)

```
┌────────────────────────────────────────┐
│  Exome Target Intervals               │
│  (SureSelect V6 Calling regions)      │
└─────────────┬──────────────────────────┘
              │
              │ ㉓ GATK SplitIntervals v4.6.1.0
              │    (병렬 처리를 위해 분할)
              ▼
┌─────────────────────────────────────────┐
│  Split Intervals                       │
│  interval_001.list ───┐                │
│  interval_002.list ───┤                │
│  interval_003.list ───┼─→ 각각 독립 처리│
│         ...           ─┤                │
│  interval_N.list   ───┘                │
└────────────────────────────────────────┘
```

### 3️⃣ GenomicsDB Import & Joint Genotyping (핵심 단계)

```
각 interval별로 독립적으로 처리:

┌──────────────────────────────────────────┐
│  interval_001 영역                       │
│                                          │
│  172 GVCFs에서 이 영역만 추출            │
└─────────────┬────────────────────────────┘
              │
              │ ㉔ GATK GenomicsDBImport v4.6.1.0
              │    (데이터베이스화)
              ▼
┌──────────────────────────────────────────┐
│  GenomicsDB workspace                   │
│  (interval_001 영역)                    │
│                                          │
│  chr1:1000  sample1:A/A sample2:A/T ... │
│  chr1:1001  sample1:G/G sample2:G/G ... │
│  ...                                     │
└─────────────┬────────────────────────────┘
              │
              │ ㉕ GATK GenotypeGVCFs v4.6.1.0
              │    (Joint Genotyping)
              │    ★ 모든 샘플 함께 재평가
              ▼
┌──────────────────────────────────────────┐
│  multi-sample VCF                       │
│  (interval_001.vcf.gz)                  │
│                                          │
│  #CHROM POS REF ALT ... sample1 sample2 │
│  chr1   1000 A   T   ... 0/1    0/0  ...│
└──────────────────────────────────────────┘

이 과정을 모든 interval에 대해 반복!
```

### 4️⃣ Hard Filtering (1차 필터링)

```
각 interval의 VCF:

┌──────────────────────┐
│ interval_001.vcf.gz  │
│ interval_002.vcf.gz  │
│       ...            │
│ interval_N.vcf.gz    │
└─────────┬────────────┘
          │
          │ ㉖ GATK VariantFiltration v4.6.1.0
          │    • ExcessHet > 54.69 필터
          │    • Target 영역 밖 필터
          ▼
┌──────────────────────────┐
│  filtered VCF (각 interval) │
└─────────┬────────────────┘
          │
          │ ㉗ GATK MakeSitesOnlyVcf v4.6.1.0
          │    (genotype 정보 제거)
          ▼
┌──────────────────────────┐
│  sites-only VCF pieces   │
└─────────┬────────────────┘
          │
          │ ㉘ GATK GatherVcfsCloud v4.6.1.0
          │    (sites-only VCF 병합)
          ▼
┌──────────────────────────────────┐
│  merged sites-only VCF          │
│  (VQSR 학습용)                  │
└──────────────────────────────────┘
```

### 5️⃣ VQSR - SNP (머신러닝 필터링)

```
┌──────────────────────────────────────────┐
│  Training Resources                      │
│  • HapMap 3.3 (truth)                   │
│  • OMNI 2.5 (truth)                     │
│  • 1000 Genomes Phase 1 (training)      │
│  • dbSNP 138 (known)                    │
└─────────────┬────────────────────────────┘
              │
              │ ㉙ GATK VariantRecalibrator v4.6.1.0
              │    (SNP 모델 학습)
              │    Annotations: AS_QD, AS_MQ, AS_FS, ...
              ▼
┌──────────────────────────────────────────┐
│  SNP VQSR Model                         │
│  (좋은 SNP vs 나쁜 SNP 구별)            │
└─────────────┬────────────────────────────┘
              │
              │ ㉚ GATK ApplyVQSR v4.6.1.0
              │    (각 SNP에 VQSLOD 점수 부여)
              │    Filter level: 99.7%
              ▼
┌──────────────────────────────────────────┐
│  SNP recalibration file                 │
│  chr1:1000  A→T  VQSLOD=5.2   PASS     │
│  chr1:2000  C→G  VQSLOD=2.1   tranche  │
│  chr1:3000  T→C  VQSLOD=-1.5  FILTER   │
└──────────────────────────────────────────┘
```

### 6️⃣ VQSR - Indel (삽입/삭제 필터링)

```
┌──────────────────────────────────────────┐
│  Training Resources                      │
│  • Mills gold standard indels (truth)   │
│  • Axiom Exome Plus (training)          │
│  • dbSNP 138 (known)                    │
└─────────────┬────────────────────────────┘
              │
              │ ㉛ GATK VariantRecalibrator v4.6.1.0
              │    (Indel 모델 학습)
              │    Annotations: AS_FS, AS_ReadPosRankSum, ...
              ▼
┌──────────────────────────────────────────┐
│  Indel VQSR Model                       │
└─────────────┬────────────────────────────┘
              │
              │ ㉜ GATK ApplyVQSR v4.6.1.0
              │    Filter level: 95.0%
              ▼
┌──────────────────────────────────────────┐
│  Indel recalibration file               │
└──────────────────────────────────────────┘
```

### 7️⃣ Apply VQSR (필터 적용)

```
┌──────────────────────┐
│ filtered VCF pieces  │  (genotype 포함)
│ (interval별)         │
└─────────┬────────────┘
          │
          │ SNP recalibration 적용
          │ ↓
          │ Indel recalibration 적용
          ▼
┌──────────────────────────┐
│  VQSR-filtered VCF       │  (interval별)
│  (high-quality variants) │
└─────────┬────────────────┘
          │
          │ ㉝ GATK GatherVcfsCloud v4.6.1.0
          │    (최종 병합, small callset용)
          ▼
┌───────────────────────────────────┐
│  Final VCF                       │
│  <callset_name>.vcf.gz│
│                                   │
│  172 samples, all variants       │
└─────────┬─────────────────────────┘
          │
          │ ㉞ Picard CollectVariantCallingMetrics v2.26.10
          │    • Ti/Tv ratio: 2.0-2.1 (exome)
          │    • Het/Hom ratio
          │    • Novel variants %
          │    • Insertion/Deletion ratio
          │
          ▼
```

### 8️⃣ Quality Control & Validation (최종 검증)

```
┌─────────────────────────────────────────┐
│  GVCFs + VCF + Haplotype Database      │
└─────────────┬───────────────────────────┘
              │
              │ ㉟ GATK CrosscheckFingerprints v4.6.1.0
              │    (샘플 신원 확인)
              │
              │    sample1 GVCF vs sample1 VCF
              │    → LOD score = 50 ✓ (일치)
              │
              │    sample1 vs sample2
              │    → LOD score = -10 ✓ (다른 사람)
              │
              ▼
┌─────────────────────────────────────────┐
│  Final Validated VCF                   │  ◀── Part 2 최종 결과물
│  <callset_name>.vcf.gz     │
│                                         │
│  172 samples                            │
│  ~100,000-500,000 variants              │
│  All high-quality, filtered             │
└─────────────────────────────────────────┘
```

---

## 📋 Part 3: Annotation (선택적)

```
┌─────────────────────────────────────────┐
│  Final VCF                             │
│  chr1:12345 A→T                        │
│  chr2:67890 C→G                        │
│  ...                                    │
└─────────────┬───────────────────────────┘
              │
              │ ㊱ Ensembl VEP v113
              │    (cache release 113, GRCh38)
              │
              │    각 변이에 대해:
              │    • 어느 유전자?  → TP53
              │    • 어떤 영향?    → missense
              │    • 아미노산 변경? → p.Arg248Trp
              │    • 해로운가?     → SIFT=0.01 (damaging)
              │    • 얼마나 흔한가? → gnomAD AF=0.0001
              │    • 임상적 의미?  → ClinVar: Pathogenic
              │
              ▼
┌─────────────────────────────────────────┐
│  Annotated VCF                         │  ◀── 최종 분석 준비 완료
│                                         │
│  chr1 12345 A→T TP53 missense         │
│     p.Arg248Trp SIFT=0.01 damaging    │
│     ClinVar=Pathogenic                 │
│                                         │
│  chr2 67890 C→G KRAS synonymous       │
│     p.Gly12Gly SIFT=NA benign         │
│                                         │
└─────────────────────────────────────────┘
```

---

## 🎯 병렬 처리 구조

### Part 1 병렬화 (샘플별)

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐       ┌─────────────┐
│  Sample 1   │  │  Sample 2   │  │  Sample 3   │  ...  │ Sample 172  │
│             │  │             │  │             │       │             │
│ FASTQ       │  │ FASTQ       │  │ FASTQ       │       │ FASTQ       │
│   ↓         │  │   ↓         │  │   ↓         │       │   ↓         │
│ uBAM        │  │ uBAM        │  │ uBAM        │       │ uBAM        │
│   ↓         │  │   ↓         │  │   ↓         │       │   ↓         │
│ aligned BAM │  │ aligned BAM │  │ aligned BAM │       │ aligned BAM │
│   ↓         │  │   ↓         │  │   ↓         │       │   ↓         │
│ BQSR        │  │ BQSR        │  │ BQSR        │       │ BQSR        │
│   ↓         │  │   ↓         │  │   ↓         │       │   ↓         │
│ GVCF        │  │ GVCF        │  │ GVCF        │       │ GVCF        │
└─────────────┘  └─────────────┘  └─────────────┘       └─────────────┘
      │                │                │                      │
      └────────────────┴────────────────┴──────────────────────┘
                              │
                              ▼
                    Joint Genotyping (Part 2)
```

### Part 2 병렬화 (Interval별)

```
                    172 GVCFs
                        │
                        ▼
            ┌───────────┴───────────┐
            │   Interval Splitting  │
            └───────────┬───────────┘
                        │
        ┌───────┬───────┼───────┬───────┐
        ▼       ▼       ▼       ▼       ▼
    ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐
    │Interval│ │Interval│ │Interval│ │  ...  │
    │   1   │ │   2   │ │   3   │ │Interval│
    │       │ │       │ │       │ │   N   │
    │ Import│ │ Import│ │ Import│ │ Import│
    │   ↓   │ │   ↓   │ │   ↓   │ │   ↓   │
    │Genotype│ │Genotype│ │Genotype│ │Genotype│
    │   ↓   │ │   ↓   │ │   ↓   │ │   ↓   │
    │ Filter│ │ Filter│ │ Filter│ │ Filter│
    │   ↓   │ │   ↓   │ │   ↓   │ │   ↓   │
    │ VQSR  │ │ VQSR  │ │ VQSR  │ │ VQSR  │
    └───┬───┘ └───┬───┘ └───┬───┘ └───┬───┘
        │         │         │         │
        └─────────┴─────────┴─────────┘
                    │
                    ▼
              Gather VCFs
                    │
                    ▼
              Final VCF
```

---

## 📊 데이터 크기 변화

```
1개 샘플 기준:

FASTQ (R1+R2)
│  20 GB
│
▼ FastqToSam
uBAM
│  25 GB
│
▼ BWA-MEM + Processing
aligned BAM
│  50 GB
│
▼ MarkDuplicates + BQSR
recalibrated BAM
│  45 GB
│
▼ samtools view (압축)
CRAM
│  15 GB  ◀── 보관
│
▼ HaplotypeCaller
GVCF
│  2-5 GB
│
× 172 samples = 344-860 GB
│
▼ Joint Genotyping
Final VCF (172 samples)
│  10-20 GB
│
▼ VEP Annotation
Annotated VCF
   15-30 GB
```

---

## ⏱️ 대략적인 소요 시간

```
┌─────────────────────────────────────────────────┐
│  Part 1: Single Sample Processing              │
│  (172 samples, 병렬 처리)                       │
│                                                  │
│  Sample당: 10-20시간                            │
│  전체: 1-2일 (병렬 처리 시)                     │
└─────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────┐
│  Part 2: Joint Genotyping                      │
│                                                  │
│  • GenomicsDB Import: 4-8시간                  │
│  • GenotypeGVCFs: 8-12시간                     │
│  • VQSR: 2-4시간                               │
│  전체: 1-2일                                    │
└─────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────┐
│  Part 3: Annotation (Optional)                 │
│                                                  │
│  • VEP: 2-4시간                                │
└─────────────────────────────────────────────────┘

총 소요 시간: 3-5일
```

---

## 🔑 핵심 체크포인트

```
✓ Part 1 완료 확인:
  └─ 172개 GVCF 파일 생성 완료
  └─ 각 GVCF 검증 통과
  └─ QC metrics 정상 범위

✓ Part 2 완료 확인:
  └─ Final VCF 생성
  └─ Ti/Tv ratio: 2.0-2.1 (exome)
  └─ Fingerprinting 일치
  └─ VQSR 필터 적용 완료

✓ 최종 산출물:
  └─ Final VCF: <callset_name>.vcf.gz
  └─ 172 samples, high-quality variants
  └─ Ready for downstream analysis
```

---

## 🎨 전체 흐름 요약 (간단 버전)

```
RAW DATA
  │
  ▼
┌──────────────────┐
│ FASTQ            │  시퀀싱 데이터
└────────┬─────────┘
         │ Part 1
         ▼
┌──────────────────┐
│ BAM Processing   │  정렬, 중복 제거, BQSR
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ GVCF (×172)      │  개별 변이 호출
└────────┬─────────┘
         │ Part 2
         ▼
┌──────────────────┐
│ Joint Genotyping │  모든 샘플 함께 분석
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ VQSR Filtering   │  머신러닝 필터링
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Final VCF        │  고품질 변이
└────────┬─────────┘
         │ Part 3
         ▼
┌──────────────────┐
│ Annotation       │  기능적 의미 부여
└────────┬─────────┘
         │
         ▼
ANALYSIS READY! ✨
```

---

이제 전체 파이프라인 흐름이 한눈에 보이시나요? 😊

