# WES 분석 파이프라인 Methods 정리

## 전체 분석 개요
본 연구의 Whole Exome Sequencing (WES) 데이터 분석은 Broad Institute의 GATK Best Practices를 기반으로 하는 2단계 파이프라인을 통해 수행되었습니다.

---

## 1. 개별 샘플 분석 단계 (Single Sample Processing)

### 파이프라인 정보
- **Pipeline**: ExomeGermlineSingleSample (Broad WARP)
- **Version**: 3.2.3
- **Workflow Engine**: Cromwell (WDL v1.0)

### 주요 도구 및 버전
- **GATK**: v4.6.1.0 (Docker: us.gcr.io/broad-gatk/gatk:4.6.1.0)
- **Python**: 2.7 (Docker: us.gcr.io/broad-gotc-prod/python:2.7)

### Reference Genome
- **Assembly**: GRCh38 (Homo sapiens assembly 38)
- **Files**:
  - Reference FASTA: Homo_sapiens_assembly38.fasta
  - Dictionary: Homo_sapiens_assembly38.dict
  - Index: Homo_sapiens_assembly38.fasta.fai

### Exome Capture Kit
- **Kit**: Agilent SureSelect Human All Exon V6
- **Interval List**: calling.interval_list
- **Evaluation Regions**: exome_evaluation_regions.v1.interval_list

### 분석 단계
1. **Alignment**
   - BWA-MEM을 이용한 리드 매핑

2. **Quality Control**
   - ValidateSamFile을 통한 파일 검증
   - Picard CollectMetrics를 이용한 QC metrics 수집

3. **Preprocessing**
   - Mark Duplicates (Picard MarkDuplicates)
   - Base Quality Score Recalibration (GATK BaseRecalibrator)
   - Apply BQSR (GATK ApplyBQSR)

4. **Variant Calling**
   - GATK HaplotypeCaller (GVCF mode)
   - Reblocking 수행 (기본 활성화)

5. **Output**
   - GVCF 파일 생성 (*.g.vcf.gz)
   - CRAM 파일 (선택적)

---

## 2. 공동 유전자형 결정 단계 (Joint Genotyping)

### 파이프라인 정보
- **Pipeline**: JointGenotyping (Broad WARP)
- **Version**: 1.7.2
- **Workflow Engine**: Cromwell (WDL v1.0)

### 주요 도구 및 버전
- **GATK**: v4.6.1.0 (Docker: us.gcr.io/broad-gatk/gatk:4.6.1.0)
- **Python**: 2.7

### Known Sites 및 Resource Files

#### dbSNP
- **Database**: dbSNP build 138
- **File**: Homo_sapiens_assembly38.dbsnp138.vcf

#### Variant Recalibration Resources
1. **HapMap**
   - Version: HapMap 3.3
   - File: hapmap_3.3.hg38.vcf.gz
   - Prior: 15 (SNP)
   - Training: True, Truth: True, Known: False

2. **OMNI**
   - Version: 1000 Genomes OMNI 2.5
   - File: 1000G_omni2.5.hg38.vcf.gz
   - Prior: 12 (SNP)
   - Training: True, Truth: True, Known: False

3. **1000 Genomes Project**
   - Phase: Phase 1
   - File: 1000G_phase1.snps.high_confidence.hg38.vcf.gz
   - Prior: 10 (SNP)
   - Training: True, Truth: False, Known: False

4. **Mills Gold Standard**
   - Type: Indels
   - File: Mills_and_1000G_gold_standard.indels.hg38.vcf.gz
   - Prior: 12 (Indel)
   - Training: True, Truth: True, Known: False

5. **Axiom Exome Plus**
   - Type: Genotypes
   - File: Axiom_Exome_Plus.genotypes.all_populations.poly.hg38.vcf.gz
   - Prior: 10 (Indel)
   - Training: True, Truth: False, Known: False

### 분석 단계

1. **Sample Validation**
   - CheckSamplesUnique: 샘플 이름 중복 확인
   - 최소 샘플 수: 50개

2. **Interval Splitting**
   - SplitIntervals (GATK)
   - Scatter mode: BALANCING_WITHOUT_INTERVAL_SUBDIVISION_WITH_OVERFLOW
   - Interval merging: OVERLAPPING_ONLY

3. **GenomicsDB Import**
   - GenomicsDBImport (GATK)
   - Batch size: 50
   - Reader threads: 5
   - Workspace consolidation 수행

4. **Joint Genotyping**
   - GenotypeGVCFs (GATK)
   - Annotations: StandardAnnotation, AS_StandardAnnotation
   - Output: Multi-sample VCF per interval

5. **Hard Filtering**
   - VariantFiltration (GATK)
   - ExcessHet threshold: 54.69 (phred-scaled p-value)
   - Target-specific filtering (SureSelect V6 intervals)

6. **Variant Quality Score Recalibration (VQSR)**

   **SNP Recalibration:**
   - Mode: SNP
   - Annotations: AS_QD, AS_MQRankSum, AS_ReadPosRankSum, AS_FS, AS_MQ, AS_SOR
   - Tranches: [100.0, 99.95, 99.9, 99.8, 99.7, 99.6, 99.5, 99.4, 99.3, 99.0, 98.0, 97.0, 90.0]
   - Filter level: 99.7
   - Max Gaussians: 6
   - Allele-specific annotations: Enabled

   **Indel Recalibration:**
   - Mode: INDEL
   - Annotations: AS_FS, AS_ReadPosRankSum, AS_MQRankSum, AS_QD, AS_SOR
   - Tranches: [100.0, 99.95, 99.9, 99.5, 99.0, 97.0, 96.0, 95.0, 94.0, 93.5, 93.0, 92.0, 91.0, 90.0]
   - Filter level: 95.0
   - Max Gaussians: 3 (조정됨)
   - Allele-specific annotations: Enabled

7. **Apply VQSR**
   - ApplyVQSR (GATK)
   - Two-stage application: Indels → SNPs
   - Create output variant index: True

8. **Quality Control**
   - CollectVariantCallingMetrics (Picard)
   - CrosscheckFingerprints (Picard)
   - Haplotype database를 이용한 샘플 identity 확인

9. **Final Output**
   - Filtered multi-sample VCF
   - Variant calling metrics
   - Fingerprinting results

### 파이프라인 특징
- **Scatter-gather 방식**: 병렬 처리를 위한 interval 기반 분산 처리
- **Small callset mode**: 1000개 이하 샘플은 VCF 통합 (gather_vcfs: true)
- **Large callset mode**: 1000개 초과 샘플은 VCF sharded 유지
- **Allele-specific VQSR**: 각 대립유전자별 독립적 품질 평가

---

## 3. Variant Annotation (선택적)

### Variant Effect Predictor (VEP)
- **Tool**: Ensembl VEP
- **Bio::DB::HTS Version**: 2.11
- **Cache**: GRCh38

---

## 샘플 정보
- **Total Samples**: 173개 샘플
- **Callset Name**: <callset_name>
- **Sample Map**: sample_list.txt / sample_map.txt

---

## 연산 환경
- **Platform**: Linux (Google Cloud Platform 최적화)
- **Containerization**: Docker
- **Workflow Engine**: Cromwell
- **Workflow Language**: WDL (Workflow Description Language) v1.0

---

## 디스크 할당
- Small disk: 100 GB
- Medium disk: 200 GB
- Large disk: 500 GB
- Huge disk: 2000 GB

---

## 주요 파라미터

### GenotypeGVCFs
- Memory: 26 GB (Java: 25 GB)
- CPU: 2 cores
- Only output calls starting in intervals: Enabled
- Merge input intervals: Enabled

### ImportGVCFs
- Memory: 30 GB (Java: 25 GB)
- CPU: 4 cores
- Reader threads: 5
- Batch size: 50

### VariantRecalibrator
- Trust all polymorphic: Enabled
- Use allele-specific annotations: Enabled
- Downsample factor (SNP): 1

---

## Quality Metrics

### Evaluation Parameters
- **dbSNP**: Build 138 사용
- **Evaluation intervals**: Exome evaluation regions v1
- **Metrics collected**:
  - Variant calling detail metrics
  - Variant calling summary metrics
  - Ti/Tv ratio
  - Het/Hom ratio
  - Insertion/Deletion ratio

---

## 참고 문헌 형식 예시

### Methods Section (영어)

```
Whole Exome Sequencing Analysis

Library preparation was performed using the Agilent SureSelect Human All Exon V6 
capture kit. Sequencing was conducted on [platform name]. Raw sequencing reads were 
processed following the Broad Institute GATK Best Practices workflow (v4.6.1.0).

Individual sample processing was performed using the ExomeGermlineSingleSample 
pipeline (v3.2.3). Briefly, reads were aligned to the GRCh38 reference genome using 
BWA-MEM. Duplicates were marked using Picard MarkDuplicates, and base quality scores 
were recalibrated using GATK BaseRecalibrator. Variant calling was performed using 
GATK HaplotypeCaller in GVCF mode with default reblocking enabled.

Joint genotyping across 173 samples was performed using the JointGenotyping pipeline 
(v1.7.2). GVCFs were imported into GenomicsDB and jointly genotyped using GATK 
GenotypeGVCFs. Variants were filtered using GATK VariantFiltration with an ExcessHet 
threshold of 54.69 and restricted to SureSelect V6 target intervals.

Variant Quality Score Recalibration (VQSR) was applied separately for SNPs and indels 
using allele-specific annotations. For SNPs, we used HapMap 3.3, OMNI 2.5, 1000 
Genomes Phase 1, and dbSNP build 138 as training resources with a truth sensitivity 
filter level of 99.7. For indels, we used Mills and 1000 Genomes gold standard indels, 
Axiom Exome Plus, and dbSNP build 138 with a filter level of 95.0. Quality control was 
performed using Picard CollectVariantCallingMetrics and CrosscheckFingerprints.

[Optional] Variant annotation was performed using Ensembl Variant Effect Predictor 
(VEP) with the GRCh38 cache.
```

### Methods Section (한국어)

```
전장 엑솜 시퀀싱 분석

라이브러리 제작은 Agilent SureSelect Human All Exon V6 capture kit을 사용하여 
수행하였으며, [플랫폼 이름]에서 시퀀싱을 진행하였다. 원시 시퀀싱 리드는 Broad 
Institute의 GATK Best Practices 워크플로우(v4.6.1.0)에 따라 처리하였다.

개별 샘플 처리는 ExomeGermlineSingleSample 파이프라인(v3.2.3)을 사용하였다. 
리드는 BWA-MEM을 이용하여 GRCh38 참조 유전체에 정렬하였고, Picard MarkDuplicates로 
중복을 표시하였으며, GATK BaseRecalibrator를 사용하여 염기 품질 점수를 재보정하였다. 
변이 호출은 GATK HaplotypeCaller를 GVCF 모드로 사용하여 수행하였으며, 기본 reblocking이 
활성화되었다.

173개 샘플에 대한 공동 유전자형 결정은 JointGenotyping 파이프라인(v1.7.2)을 사용하였다. 
GVCF는 GenomicsDB로 가져온 후 GATK GenotypeGVCFs를 사용하여 공동 유전자형 결정을 
수행하였다. 변이는 GATK VariantFiltration을 사용하여 ExcessHet 임계값 54.69로 필터링하였고, 
SureSelect V6 타겟 인터벌로 제한하였다.

Variant Quality Score Recalibration (VQSR)은 대립유전자별 어노테이션을 사용하여 SNP와 
indel에 대해 별도로 적용하였다. SNP의 경우 HapMap 3.3, OMNI 2.5, 1000 Genomes Phase 1, 
그리고 dbSNP build 138을 훈련 자원으로 사용하였으며, truth sensitivity filter level은 
99.7로 설정하였다. Indel의 경우 Mills and 1000 Genomes gold standard indels, Axiom 
Exome Plus, 그리고 dbSNP build 138을 사용하였으며, filter level은 95.0으로 설정하였다. 
품질 관리는 Picard CollectVariantCallingMetrics와 CrosscheckFingerprints를 사용하여 
수행하였다.

[선택사항] 변이 어노테이션은 Ensembl Variant Effect Predictor (VEP)를 사용하여 GRCh38 
캐시로 수행하였다.
```

---

## 추가 정보

### Key Features of This Pipeline
1. **Industry Standard**: Broad Institute GATK Best Practices 준수
2. **Scalability**: 50-1000+ 샘플 처리 가능
3. **Quality**: Allele-specific VQSR 적용
4. **Reproducibility**: Docker 컨테이너 기반 실행
5. **Traceability**: WDL 워크플로우로 완전한 추적 가능

### 파이프라인 파일 위치
- **Joint Genotyping WDL**: `$HOME/last_project/WES/wes_dockstore_script_only250508/JointGenotyping.wdl`
- **Tasks WDL**: `$HOME/last_project/WES/wes_dockstore_script_only250508/JointGenotypingTasks.wdl`
- **Configuration**: `$HOME/last_project/WES/wes_docker/Dockstore.json`
- **Sample List**: `$HOME/last_project/WES/wes_docker/sample_list.txt`

---

**작성일**: 2025년 10월 27일
**Pipeline Version**: GATK 4.6.1.0, JointGenotyping 1.7.2, ExomeGermlineSingleSample 3.2.3

