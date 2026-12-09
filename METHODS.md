# Methods (manuscript text)

> 논문/보고서에 바로 붙일 수 있는 영문 methods 문단. 버전 표와 재현 절차는 [`README.md`](README.md).

## Whole-exome sequencing experiment

DNA was extracted from peripheral blood samples collected from patients who provided informed consents. WES libraries were prepared using the SureSelectXT Library Prep Kit (Agilent Technologies, Santa Clara, CA, USA) and paired-end reads were sequenced using a NovaSeq system according to the manufacturer's suggested protocol (Illumina Inc., San Diego, CA, USA).

## Pre-processing and QC

The data were pre-processed with reference to GATK Best Practices [1], utilizing workflows based on the Exome Germline Single Sample (v3.2.3) and JointGenotyping (v1.7.2) frameworks [2]. Paired-end fastq files were converted into unmapped BAM (uBAM) format using GATK FastqToSam (v4.6.1.0) [3] with appropriate read group metadata (sample name, library, platform unit, etc.) assigned. Prior to alignment, exome-specific resources for contamination screening were generated using bedtools (v2.27.1) [4]. Initial uBAM quality metrics were assessed using Picard CollectQualityYieldMetrics (Picard Tools v2.26.10, https://github.com/broadinstitute/picard). Sequence alignment was performed using BWA-MEM v0.7.15 [5] against the GRCh38 reference genome (Broad GATK Resource Bundle v0, UCSC build 38; gcp-public-data--broad-references/hg38/v0). Metadata from uBAMs was merged with aligned reads via Picard MergeBamAlignment (Picard Tools v2.26.10). Post-alignment QC for unsorted read-groups was conducted with Picard CollectMultipleMetrics. Aggregated BAMs were then processed with Picard MarkDuplicates (Picard Tools v2.26.10), assuming queryname-sorted order, followed by coordinate sorting with Picard SortSam. Sample contamination was estimated using VerifyBamID (v1.0.1) [6]. Base Quality Score Recalibration (BQSR) was applied using GATK BaseRecalibrator (v4.3.0.0) and GATK ApplyBQSR (v4.3.0.0) [3]. Recalibrated BAMs from parallelized BQSR steps were merged using Picard GatherBamFiles. Exome capture efficiency metrics were collected using Picard CollectHsMetrics (Picard Tools v2.26.10). Final recalibrated BAMs were converted to CRAM format using samtools view (v1.11) [7] and validated with Picard ValidateSamFile (Picard Tools v2.26.10).

## Single sample variant calling

Germline variant calling for individual samples was executed in GVCF mode using GATK HaplotypeCaller (v4.6.1.0) [3], with the default annotation set. This step was parallelized by splitting the variant calling interval list with Picard IntervalListTools. Resulting GVCFs were merged with Picard MergeVcfs and optionally reblocked using GATK ReblockGVCF (v4.6.1.0) [3]. Final single-sample GVCFs were validated with GATK ValidateVariants, and variant metrics were collected with Picard CollectVariantCallingMetrics.

## Multi-sample joint calling and variant annotation

For multi-sample joint calling, a sample map file linking sample names to GVCF paths was generated using the GATK utility WDL script 'generate-sample-map' (https://github.com/gatk-workflows/utility-wdls). After sample list validation (CheckSamplesUnique task), genomic intervals were split using GATK SplitIntervals (v4.6.1.0) [3]. GVCFs were imported into a GenomicsDB workspace per interval using GATK GenomicsDBImport (v4.6.1.0) [3], followed by joint genotyping with GATK GenotypeGVCFs (v4.6.1.0) [3]. Initial variant filtering was performed with GATK VariantFiltration, and sites-only VCFs were created using GATK MakeSitesOnlyVcf and subsequently merged with GATK GatherVcfsCloud (all v4.6.1.0). Variant Quality Score Recalibration (VQSR) was then applied for both SNPs and indels using GATK VariantRecalibrator (v4.6.1.0) and GATK ApplyVQSR (v4.6.1.0) [3]. For small callsets, final VQSR-applied VCFs were aggregated using GATK GatherVcfsCloud (v4.6.1.0), and comprehensive quality control was conducted on the merged VCF using Picard CollectVariantCallingMetrics (Picard Tools v2.26.10). Inter-sample genetic consistency was verified using GATK CrosscheckFingerprints (v4.6.1.0) [3]. Variants were annotated with Ensembl VEP v113 (cache release 113, GRCh38) [8] using default settings.

---

## References (번호 매칭용)

1. GATK Best Practices — https://gatk.broadinstitute.org/hc/en-us/sections/360007226651
2. Broad WARP (WDL Analysis Research Pipelines) — https://github.com/broadinstitute/warp
3. GATK (McKenna et al., *Genome Res* 2010 / Van der Auwera & O'Connor, *Genomics in the Cloud* 2020)
4. bedtools (Quinlan & Hall, *Bioinformatics* 2010)
5. BWA-MEM (Li & Durbin, *Bioinformatics* 2009 / Li, arXiv:1303.3997)
6. VerifyBamID (Jun et al., *Am J Hum Genet* 2012)
7. samtools (Danecek et al., *GigaScience* 2021)
8. Ensembl VEP (McLaren et al., *Genome Biol* 2016)

## 원문 대비 수정점

- `BWA-MEM v0.7` → **`v0.7.15`**: WARP 3.2.3 의 aligner docker 태그(`samtools-picard-bwa:1.0.2-0.7.15-2.26.10-...`)에서 확인된 정확한 버전.
- `Novaseq` → `NovaSeq`, `SanDiego` → `San Diego` (표기 교정).
