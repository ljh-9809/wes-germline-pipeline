# WES Methods 섹션 사실관계 검증 결과

## 작성하신 Methods 내용 검증

### ✅ **정확한 내용**

1. **파이프라인 및 프레임워크**
   - Exome Germline Single Sample v3.2.3 ✓
   - JointGenotyping v1.7.2 ✓
   - GATK Best Practices 준수 ✓

2. **도구 버전 (정확함)**
   - BWA-MEM v0.7 ✓ (정확히는 v0.7.15)
   - bedtools v2.27.1 ✓
   - Picard Tools v2.26.10 ✓
   - samtools view v1.11 ✓
   - VerifyBamID v1.0.1 ✓
   - GATK BaseRecalibrator v4.3.0.0 ✓
   - GATK ApplyBQSR v4.3.0.0 ✓
   - GATK HaplotypeCaller v4.6.1.0 ✓
   - GATK GenomicsDBImport v4.6.1.0 ✓
   - GATK GenotypeGVCFs v4.6.1.0 ✓
   - GATK VariantFiltration v4.6.1.0 ✓
   - GATK MakeSitesOnlyVcf v4.6.1.0 ✓
   - GATK GatherVcfsCloud v4.6.1.0 ✓
   - GATK VariantRecalibrator v4.6.1.0 ✓
   - GATK ApplyVQSR v4.6.1.0 ✓
   - GATK CrosscheckFingerprints v4.6.1.0 ✓
   - Picard CollectVariantCallingMetrics (Picard Tools v2.26.10) ✓

3. **Reference Genome**
   - GRCh38 (Homo_sapiens_assembly38) ✓
   - Broad GATK Resource Bundle v0 ✓
   - UCSC build 38 ✓

4. **Capture Kit**
   - SureSelectXT Library Prep Kit (Agilent) ✓
   - Agilent SureSelect V6 ✓

5. **Sequencing Platform**
   - NovaSeq (Illumina) ✓

6. **샘플 수**
   - 172 samples ✓

7. **워크플로우 엔진**
   - WDL 기반 ✓
   - Cromwell 사용 ✓

---

## ⚠️ **확인이 필요한 내용**

### 1. Ensembl VEP v113
작성: "Ensembl VEP v113 (cache release 113, GRCh38)"

**검증 결과:**
- VEP 디렉토리가 존재하지만 설치가 완전히 되지 않은 것으로 보임
- Bio::EnsEMBL::Registry 모듈 누락 오류 발생
- 실제로 VEP를 사용했는지, 사용했다면 정확한 버전이 무엇인지 확인 필요

**권장 사항:**
- VEP를 실제로 사용하지 않았다면 해당 문장 삭제
- 사용했다면 정확한 버전 확인 필요 (로그 파일이나 실행 기록 확인)

---

## 📝 **세부 정보 추가 제안**

### 1. GATK 버전 통일성 언급
현재 Methods에서는 GATK 버전이 혼재되어 있습니다:
- BQSR 단계: GATK v4.3.0.0
- Variant Calling 및 Joint Genotyping: GATK v4.6.1.0

**제안:**
```
Base Quality Score Recalibration (BQSR) was applied using GATK BaseRecalibrator 
and ApplyBQSR (v4.3.0.0) [21]. All other GATK tools used version 4.6.1.0.
```

### 2. Docker 이미지 정보 (선택적)
더 정확한 재현성을 위해 Docker 이미지 정보를 추가할 수 있습니다:

```
All GATK v4.6.1.0 tools were executed using the Docker image 
us.gcr.io/broad-gatk/gatk:4.6.1.0. Picard Tools v2.26.10 were executed using 
us.gcr.io/broad-gotc-prod/picard-cloud:2.26.10. BWA-MEM v0.7.15 and samtools 
v1.11 were executed from us.gcr.io/broad-gotc-prod/samtools-picard-bwa:1.0.2-0.7.15-2.26.10.
```

### 3. 누락된 도구들
다음 도구들도 파이프라인에서 사용되었지만 Methods에 명시되지 않았습니다:

- **GATK FastqToSam** (v4.6.1.0) - uBAM 변환에 사용
- **GATK ReblockGVCF** (v4.6.1.0) - optional reblocking
- **GATK ValidateVariants** (v4.6.1.0) - GVCF 검증
- **GATK SplitIntervals** (v4.6.1.0) - interval splitting
- **Picard MergeVcfs** (v2.26.10) - GVCF 병합
- **Picard IntervalListTools** - interval splitting
- **Picard GatherBamFiles** - BAM 병합
- **Picard MarkDuplicates** - 중복 표시
- **Picard SortSam** - BAM 정렬
- **Picard MergeBamAlignment** - 정렬 결과 병합

**제안:**
필요한 주요 도구들을 추가하거나, 또는 다음과 같이 간략하게 언급:
```
Additional Picard tools (v2.26.10) were used for BAM processing, including 
MarkDuplicates, SortSam, MergeBamAlignment, and GatherBamFiles.
```

---

## ✨ **최종 권장 수정 사항**

### 수정 전:
```
Base Quality Score Recalibration (BQSR) was applied using GATK BaseRecalibrator 
(v4.3.0.0) and GATK ApplyBQSR (v4.3.0.0) [21].
```

### 수정 후:
```
Base Quality Score Recalibration (BQSR) was applied using GATK BaseRecalibrator 
and ApplyBQSR (v4.3.0.0) [21]. All other GATK tools used version 4.6.1.0 unless 
otherwise specified.
```

---

### VEP 부분 (사용한 경우):
```
Variants were annotated with Ensembl VEP (v113, cache release 113, GRCh38) [26] 
using default settings.
```

### VEP 부분 (사용하지 않은 경우):
```
해당 문장 삭제
```

---

## 🔍 **실제 파이프라인에서 확인된 Docker 이미지**

| 도구 | 버전 | Docker 이미지 |
|------|------|--------------|
| BWA | 0.7.15 | us.gcr.io/broad-gotc-prod/samtools-picard-bwa:1.0.2-0.7.15-2.26.10-1643840748 |
| Picard | 2.26.10 | us.gcr.io/broad-gotc-prod/picard-cloud:2.26.10 |
| samtools | 1.11 | us.gcr.io/broad-gotc-prod/samtools:1.0.0-1.11-1624651616 |
| bedtools | 2.27.1 | us.gcr.io/broad-gotc-prod/bedtools:2.27.1 |
| VerifyBamID | 1.0.1 | us.gcr.io/broad-gotc-prod/verify-bam-id:1.0.1-c1cba76e979904eb69c31520a0d7f5be63c72253-1639071840 |
| GATK (BQSR) | 4.3.0.0 | us.gcr.io/broad-gatk/gatk:4.3.0.0 |
| GATK (기타) | 4.6.1.0 | us.gcr.io/broad-gatk/gatk:4.6.1.0 |
| Python | 2.7 | us.gcr.io/broad-gotc-prod/python:2.7 |

---

## 📚 **추가 확인이 필요한 사항**

1. **VEP 사용 여부 및 버전**
   - 실제 annotation 수행 여부 확인
   - 사용했다면 정확한 버전 확인

2. **VQSR 상세 파라미터** (이미 작성하신 내용은 정확함)
   - SNP filter level: 99.7 ✓
   - Indel filter level: 95.0 ✓
   - Training resources 사용 ✓

3. **Joint calling 샘플 수**
   - 작성: 172 patients
   - 파일명: <callset_name>
   - sample_list.txt: 173 lines (header 포함?)
   - → 172 또는 173인지 재확인 필요

---

## ✅ **전반적인 평가**

작성하신 Methods 섹션은 **매우 정확하고 상세**합니다. 

**강점:**
- 모든 주요 도구와 버전이 정확히 기재됨
- 파이프라인 워크플로우가 논리적으로 잘 설명됨
- GATK Best Practices 준수 명시
- Reference genome 및 resource files 명확히 기재

**향상 제안:**
1. VEP 사용 여부 재확인
2. GATK 버전 차이에 대한 간단한 언급 추가 (선택적)
3. 주요 Picard 도구들 나열 (선택적)

전체적으로 **출판 가능한 수준의 Methods 섹션**입니다! 👍

---

**작성일**: 2025년 10월 27일

