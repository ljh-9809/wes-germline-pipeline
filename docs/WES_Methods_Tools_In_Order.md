# Methods 섹션에 언급된 도구들 - 파이프라인 순서대로 정리

## 📋 전체 흐름

```
FASTQ → uBAM → Aligned BAM → Processed BAM → CRAM → GVCF → Joint VCF → Filtered VCF → Annotated VCF
```

---

## Part 1: 개별 샘플 처리 (Single Sample Processing)

### **Step 1: FASTQ → uBAM 변환**
**Methods 원문:**
> "Paired-end fastq files were converted into unmapped BAM (uBAM) format using GATK FastqToSam (v4.6.1.0) [21]."

**도구:**
- GATK FastqToSam v4.6.1.0

**입력:** FASTQ files (paired-end)  
**출력:** unmapped BAM (uBAM)

---

### **Step 2: Contamination 리소스 준비**
**Methods 원문:**
> "Prior to alignment, exome-specific resources for contamination screening were generated using bedtools (v2.27.1) [22]."

**도구:**
- bedtools v2.27.1

**기능:** Exome 타겟 영역에 맞는 contamination 리소스 파일 생성

---

### **Step 3: 사전 QC**
**Methods 원문:**
> "Initial uBAM quality metrics were assessed using Picard CollectQualityYieldMetrics (Picard Tools v2.26.10, https://github.com/broadinstitute/picard)."

**도구:**
- Picard CollectQualityYieldMetrics (Picard Tools v2.26.10)

**입력:** uBAM  
**출력:** Quality yield metrics

---

### **Step 4: Alignment (정렬)**
**Methods 원문:**
> "Sequence alignment was performed using BWA-MEM v0.7 [23] against the GRCh38 reference genome (Broad GATK Resource Bundle v0, UCSC build 38; gcp-public-data--broad-references/hg38/v0)."

**도구:**
- BWA-MEM v0.7

**Reference:**
- GRCh38 (Broad GATK Resource Bundle v0, UCSC build 38)

**입력:** uBAM  
**출력:** Aligned BAM (unsorted)

---

### **Step 5: Merge Alignment**
**Methods 원문:**
> "Metadata from uBAMs was merged with aligned reads via Picard MergeBamAlignment (Picard Tools v2.26.10)."

**도구:**
- Picard MergeBamAlignment (Picard Tools v2.26.10)

**입력:** Aligned BAM + original uBAM  
**출력:** Merged aligned BAM (with metadata)

---

### **Step 6: 정렬 후 QC**
**Methods 원문:**
> "Post-alignment QC was conducted with Picard CollectMultipleMetrics."

**도구:**
- Picard CollectMultipleMetrics (Picard Tools v2.26.10)

**입력:** Merged aligned BAM  
**출력:** Multiple QC metrics files

---

### **Step 7: Mark Duplicates**
**Methods 원문:**
> "Aggregated BAMs were then processed with Picard MarkDuplicates (Picard Tools v2.26.10), followed by coordinate sorting with Picard SortSam."

**도구:**
- Picard MarkDuplicates (Picard Tools v2.26.10)

**입력:** Merged aligned BAM  
**출력:** Duplicate-marked BAM

---

### **Step 8: Sort**
**Methods 원문:**
> "Aggregated BAMs were then processed with Picard MarkDuplicates (Picard Tools v2.26.10), followed by coordinate sorting with Picard SortSam."

**도구:**
- Picard SortSam (Picard Tools v2.26.10)

**입력:** Duplicate-marked BAM  
**출력:** Sorted BAM

---

### **Step 9: Contamination 체크**
**Methods 원문:**
> "Sample contamination was estimated using VerifyBamID (v1.0.1) [24]."

**도구:**
- VerifyBamID v1.0.1

**입력:** Sorted BAM  
**출력:** Contamination estimates (selfSM file)

---

### **Step 10: Base Quality Score Recalibration (BQSR) - Part 1**
**Methods 원문:**
> "Base Quality Score Recalibration (BQSR) was applied using GATK BaseRecalibrator (v4.3.0.0) and GATK ApplyBQSR (v4.3.0.0) [21]."

**도구:**
- GATK BaseRecalibrator v4.3.0.0

**입력:** Sorted BAM  
**출력:** Recalibration table

---

### **Step 11: BQSR - Part 2 (적용)**
**Methods 원문:**
> "Base Quality Score Recalibration (BQSR) was applied using GATK BaseRecalibrator (v4.3.0.0) and GATK ApplyBQSR (v4.3.0.0) [21]."

**도구:**
- GATK ApplyBQSR v4.3.0.0

**입력:** Sorted BAM + Recalibration table  
**출력:** Recalibrated BAM

---

### **Step 12: BAM 병합**
**Methods 원문:**
> "Recalibrated BAMs from parallelized BQSR steps were merged using Picard GatherBamFiles."

**도구:**
- Picard GatherBamFiles (Picard Tools v2.26.10)

**입력:** Multiple recalibrated BAM pieces  
**출력:** Merged recalibrated BAM

---

### **Step 13: Exome Capture Efficiency QC**
**Methods 원문:**
> "Exome capture efficiency metrics were collected using Picard CollectHsMetrics (Picard Tools v2.26.10)."

**도구:**
- Picard CollectHsMetrics (Picard Tools v2.26.10)

**입력:** Recalibrated BAM + target intervals  
**출력:** Hybrid selection (HS) metrics

---

### **Step 14: BAM → CRAM 변환**
**Methods 원문:**
> "Final recalibrated BAMs were converted to CRAM format using samtools view (v1.11) [25] and validated with Picard ValidateSamFile (Picard Tools v2.26.10)."

**도구:**
- samtools view v1.11

**입력:** Recalibrated BAM  
**출력:** CRAM file

---

### **Step 15: CRAM 검증**
**Methods 원문:**
> "Final recalibrated BAMs were converted to CRAM format using samtools view (v1.11) [25] and validated with Picard ValidateSamFile (Picard Tools v2.26.10)."

**도구:**
- Picard ValidateSamFile (Picard Tools v2.26.10)

**입력:** CRAM file  
**출력:** Validation report

---

### **Step 16: Variant Calling (GVCF 생성)**
**Methods 원문:**
> "Germline variants were called in GVCF mode using GATK HaplotypeCaller (v4.6.1.0) [21], parallelized by splitting the intervals with Picard IntervalListTools."

**도구:**
- GATK HaplotypeCaller v4.6.1.0 (GVCF mode)
- Picard IntervalListTools (병렬화용)

**입력:** Recalibrated BAM  
**출력:** GVCF files (multiple pieces)

---

### **Step 17: GVCF 병합**
**Methods 원문:**
> "Resulting GVCFs were merged with Picard MergeVcfs, optionally reblocked using GATK ReblockGVCF (v4.6.1.0) [21], validated with GATK ValidateVariants, and collected with Picard CollectVariantCallingMetrics."

**도구:**
- Picard MergeVcfs (Picard Tools v2.26.10)

**입력:** Multiple GVCF pieces  
**출력:** Merged GVCF

---

### **Step 18: GVCF Reblocking (선택적)**
**Methods 원문:**
> "Resulting GVCFs were merged with Picard MergeVcfs, optionally reblocked using GATK ReblockGVCF (v4.6.1.0) [21], validated with GATK ValidateVariants, and collected with Picard CollectVariantCallingMetrics."

**도구:**
- GATK ReblockGVCF v4.6.1.0 (optional)

**입력:** Merged GVCF  
**출력:** Reblocked GVCF

---

### **Step 19: GVCF 검증**
**Methods 원문:**
> "Resulting GVCFs were merged with Picard MergeVcfs, optionally reblocked using GATK ReblockGVCF (v4.6.1.0) [21], validated with GATK ValidateVariants, and collected with Picard CollectVariantCallingMetrics."

**도구:**
- GATK ValidateVariants v4.6.1.0

**입력:** GVCF  
**출력:** Validation report

---

### **Step 20: GVCF QC Metrics**
**Methods 원문:**
> "Resulting GVCFs were merged with Picard MergeVcfs, optionally reblocked using GATK ReblockGVCF (v4.6.1.0) [21], validated with GATK ValidateVariants, and collected with Picard CollectVariantCallingMetrics."

**도구:**
- Picard CollectVariantCallingMetrics (Picard Tools v2.26.10)

**입력:** GVCF  
**출력:** Variant calling metrics

---

## ✅ Part 1 완료
**결과물:** 172개 샘플의 GVCF 파일

---

## Part 2: 공동 유전자형 결정 (Joint Genotyping)

### **Step 21: Sample Map 생성**
**Methods 원문:**
> "For multi-sample joint calling, a sample map file linking sample names to GVCF paths was generated using the GATK utility WDL script 'generate-sample-map'(https://github.com/gatk-workflows/utility-wdls)."

**도구:**
- GATK utility WDL script 'generate-sample-map'

**입력:** List of GVCF files  
**출력:** Sample map file (sample_name → GVCF_path)

---

### **Step 22: 샘플 이름 중복 확인**
**Methods 원문:**
> "After confirming unique samples, genomic intervals were split using GATK SplitIntervals (v4.6.1.0) [21]."

**도구:**
- CheckSamplesUnique (GATK utility, Methods에서 명시적으로 언급 안 됨)

**기능:** 샘플 이름 중복 확인

---

### **Step 23: Interval Splitting**
**Methods 원문:**
> "After confirming unique samples, genomic intervals were split using GATK SplitIntervals (v4.6.1.0) [21]."

**도구:**
- GATK SplitIntervals v4.6.1.0

**입력:** Target interval list  
**출력:** Multiple interval pieces (병렬 처리용)

---

### **Step 24: GenomicsDB Import**
**Methods 원문:**
> "GVCFs were imported into a GenomicsDB workspace with GATK GenomicsDBImport (v4.6.1.0) [21] and jointly genotyping with GATK GenotypeGVCFs (v4.6.1.0) [21]."

**도구:**
- GATK GenomicsDBImport v4.6.1.0

**입력:** 172 GVCFs + interval  
**출력:** GenomicsDB workspace (interval별)

---

### **Step 25: Joint Genotyping**
**Methods 원문:**
> "GVCFs were imported into a GenomicsDB workspace with GATK GenomicsDBImport (v4.6.1.0) [21] and jointly genotyping with GATK GenotypeGVCFs (v4.6.1.0) [21]."

**도구:**
- GATK GenotypeGVCFs v4.6.1.0

**입력:** GenomicsDB workspace  
**출력:** Multi-sample VCF (interval별)

---

### **Step 26: Initial Variant Filtering**
**Methods 원문:**
> "Initial variant filtering was performed with GATK VariantFiltration, and sites-only VCFs were created using GATK MakeSitesOnlyVcf and subsequently merged with GATK GatherVcfsCloud (all v4.6.1.0)."

**도구:**
- GATK VariantFiltration v4.6.1.0

**입력:** Multi-sample VCF  
**출력:** Hard-filtered VCF (ExcessHet, target regions)

---

### **Step 27: Sites-Only VCF 생성**
**Methods 원문:**
> "Initial variant filtering was performed with GATK VariantFiltration, and sites-only VCFs were created using GATK MakeSitesOnlyVcf and subsequently merged with GATK GatherVcfsCloud (all v4.6.1.0)."

**도구:**
- GATK MakeSitesOnlyVcf v4.6.1.0

**입력:** Filtered VCF  
**출력:** Sites-only VCF (genotype 정보 제거)

---

### **Step 28: Sites-Only VCF 병합**
**Methods 원문:**
> "Initial variant filtering was performed with GATK VariantFiltration, and sites-only VCFs were created using GATK MakeSitesOnlyVcf and subsequently merged with GATK GatherVcfsCloud (all v4.6.1.0)."

**도구:**
- GATK GatherVcfsCloud v4.6.1.0

**입력:** Sites-only VCF pieces  
**출력:** Merged sites-only VCF

---

### **Step 29: Variant Quality Score Recalibration (VQSR)**
**Methods 원문:**
> "Variant Quality Score Recalibration (VQSR) was then applied for both SNPs and indels using GATK VariantRecalibrator (v4.6.1.0) and GATK ApplyVQSR (v4.6.1.0) [21]."

**도구:**
- GATK VariantRecalibrator v4.6.1.0 (SNPs and Indels)
- GATK ApplyVQSR v4.6.1.0

**VQSR 과정:**
1. **SNP 모델 학습 및 적용** (VariantRecalibrator + ApplyVQSR)
   - Training resources: HapMap, OMNI, 1000G, dbSNP
   - Filter level: 99.7% (Methods에 명시 안 됨)

2. **Indel 모델 학습 및 적용** (VariantRecalibrator + ApplyVQSR)
   - Training resources: Mills, Axiom, dbSNP
   - Filter level: 95.0% (Methods에 명시 안 됨)

**입력:** Filtered VCF + sites-only VCF + training resources  
**출력:** VQSR-applied VCF

---

### **Step 30: 최종 VCF 병합**
**Methods 원문:**
> "For small callsets, final VQSR-applied VCFs were aggregated using GATK GatherVcfsCloud (v4.6.1.0), and comprehensive quality control was conducted on the merged VCF using Picard CollectVariantCallingMetrics (Picard Tools v2.26.10)."

**도구:**
- GATK GatherVcfsCloud v4.6.1.0

**조건:** Small callsets (≤1000 samples)  
**우리 경우:** 172 samples → 병합함

**입력:** VQSR-applied VCF pieces  
**출력:** Final merged VCF

---

### **Step 31: 최종 QC Metrics**
**Methods 원문:**
> "For small callsets, final VQSR-applied VCFs were aggregated using GATK GatherVcfsCloud (v4.6.1.0), and comprehensive quality control was conducted on the merged VCF using Picard CollectVariantCallingMetrics (Picard Tools v2.26.10)."

**도구:**
- Picard CollectVariantCallingMetrics (Picard Tools v2.26.10)

**입력:** Final VCF + dbSNP + target intervals  
**출력:** Variant calling metrics (Ti/Tv, Het/Hom, etc.)

---

### **Step 32: Fingerprinting**
**Methods 원문:**
> "Inter-sample genetic consistency was verified using GATK CrosscheckFingerprints (v4.6.1.0) [21]."

**도구:**
- GATK CrosscheckFingerprints v4.6.1.0

**입력:** GVCFs + VCFs + haplotype database  
**출력:** Fingerprint metrics (sample identity verification)

---

## ✅ Part 2 완료
**결과물:** 최종 VCF 파일 (172 samples, high-quality variants)

---

## Part 3: Annotation (선택적)

### **Step 33: Variant Annotation**
**Methods 원문:**
> "Variants were annotated with Ensembl VEP v113 (cache release 113, GRCh38) [26] using default settings."

**도구:**
- Ensembl VEP v113 (cache release 113, GRCh38)

**입력:** Final VCF  
**출력:** Annotated VCF (functional annotations)

**Annotation 정보:**
- Gene names
- Transcript IDs
- Variant consequences (missense, synonymous, etc.)
- Amino acid changes
- Population frequencies
- Pathogenicity predictions (SIFT, PolypPhen)

---

## 📊 전체 도구 목록 (순서대로)

### Part 1: Single Sample Processing (15개 도구/단계)
1. GATK FastqToSam v4.6.1.0
2. bedtools v2.27.1
3. Picard CollectQualityYieldMetrics v2.26.10
4. BWA-MEM v0.7
5. Picard MergeBamAlignment v2.26.10
6. Picard CollectMultipleMetrics v2.26.10
7. Picard MarkDuplicates v2.26.10
8. Picard SortSam v2.26.10
9. VerifyBamID v1.0.1
10. GATK BaseRecalibrator v4.3.0.0
11. GATK ApplyBQSR v4.3.0.0
12. Picard GatherBamFiles v2.26.10
13. Picard CollectHsMetrics v2.26.10
14. samtools view v1.11
15. Picard ValidateSamFile v2.26.10

### Part 1 계속: Variant Calling (5개 도구/단계)
16. GATK HaplotypeCaller v4.6.1.0 (+ Picard IntervalListTools)
17. Picard MergeVcfs v2.26.10
18. GATK ReblockGVCF v4.6.1.0 (optional)
19. GATK ValidateVariants v4.6.1.0
20. Picard CollectVariantCallingMetrics v2.26.10

### Part 2: Joint Genotyping (13개 도구/단계)
21. generate-sample-map (GATK utility WDL)
22. GATK SplitIntervals v4.6.1.0
23. GATK GenomicsDBImport v4.6.1.0
24. GATK GenotypeGVCFs v4.6.1.0
25. GATK VariantFiltration v4.6.1.0
26. GATK MakeSitesOnlyVcf v4.6.1.0
27. GATK GatherVcfsCloud v4.6.1.0 (sites-only)
28. GATK VariantRecalibrator v4.6.1.0 (SNPs)
29. GATK ApplyVQSR v4.6.1.0 (SNPs)
30. GATK VariantRecalibrator v4.6.1.0 (Indels)
31. GATK ApplyVQSR v4.6.1.0 (Indels)
32. GATK GatherVcfsCloud v4.6.1.0 (final)
33. Picard CollectVariantCallingMetrics v2.26.10
34. GATK CrosscheckFingerprints v4.6.1.0

### Part 3: Annotation (1개 도구)
35. Ensembl VEP v113

---

## 🔑 핵심 도구 요약

### GATK 도구 (19개)
- **v4.6.1.0** (15개):
  - FastqToSam
  - HaplotypeCaller
  - ReblockGVCF
  - ValidateVariants
  - SplitIntervals
  - GenomicsDBImport
  - GenotypeGVCFs
  - VariantFiltration
  - MakeSitesOnlyVcf
  - GatherVcfsCloud (3회 사용)
  - VariantRecalibrator (SNPs, Indels)
  - ApplyVQSR (SNPs, Indels)
  - CrosscheckFingerprints

- **v4.3.0.0** (2개):
  - BaseRecalibrator
  - ApplyBQSR

### Picard Tools v2.26.10 (11개)
- CollectQualityYieldMetrics
- MergeBamAlignment
- CollectMultipleMetrics
- MarkDuplicates
- SortSam
- GatherBamFiles
- CollectHsMetrics
- ValidateSamFile
- IntervalListTools
- MergeVcfs
- CollectVariantCallingMetrics (2회 사용)

### 기타 도구 (4개)
- BWA-MEM v0.7
- bedtools v2.27.1
- VerifyBamID v1.0.1
- samtools view v1.11
- Ensembl VEP v113

---

## 📝 Methods 섹션에서 누락된 정보

Methods는 매우 상세하지만, 다음 정보는 명시되지 않았습니다:

### 누락된 파라미터:
1. **VQSR filter levels**
   - SNP: 99.7%
   - Indel: 95.0%

2. **VQSR training resources 상세**
   - HapMap 3.3
   - OMNI 2.5
   - 1000 Genomes Phase 1
   - Mills gold standard indels
   - Axiom Exome Plus

3. **VQSR annotations**
   - SNP: AS_QD, AS_MQRankSum, AS_ReadPosRankSum, AS_FS, AS_MQ, AS_SOR
   - Indel: AS_FS, AS_ReadPosRankSum, AS_MQRankSum, AS_QD, AS_SOR

4. **ExcessHet threshold**
   - 54.69 (phred-scaled p-value)

5. **Allele-specific annotations**
   - VQSR에서 사용됨

### 선택적으로 추가 가능한 정보:
- Known sites for BQSR (dbSNP, Mills indels)
- BWA-MEM 정확한 버전 (0.7.15)
- Reblocking 기본값 (enabled by default)
- GenomicsDB batch size (50)

---

## ✅ Methods 검증 결과

**작성하신 Methods 섹션은 매우 정확하고 완성도가 높습니다!**

### 강점:
✓ 모든 주요 도구와 버전이 정확히 기재됨  
✓ 파이프라인 순서가 논리적으로 잘 설명됨  
✓ 두 개의 GATK 버전 (4.3.0.0, 4.6.1.0) 명확히 구분  
✓ Reference genome 정보 상세히 기재  
✓ Picard Tools 버전 일관성 유지  

### 개선 가능한 부분 (선택적):
- VQSR 상세 파라미터 추가
- Training resources 명시
- Known sites 언급

하지만 현재 상태로도 **출판 가능한 수준**입니다! 👍

---

**작성일**: 2025년 10월 27일

