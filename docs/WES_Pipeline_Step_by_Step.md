# WES 분석 파이프라인 전체 과정 (단계별 설명)

## 🧬 전체 흐름 개요

```
시퀀싱 데이터 (FASTQ)
    ↓
개별 샘플 처리 (172개 샘플 각각)
    ↓
GVCF 파일 생성 (172개)
    ↓
공동 유전자형 결정 (172개 샘플 함께 분석)
    ↓
최종 VCF 파일 (모든 변이 정보 포함)
```

---

## 📋 Part 1: 개별 샘플 처리 (Single Sample Processing)

### 🎯 목적: 각 샘플의 시퀀싱 데이터 → 고품질 GVCF 파일

---

### **Step 1: FASTQ → uBAM 변환**
**도구**: GATK FastqToSam

```
입력: paired-end FASTQ 파일 (Read1.fastq, Read2.fastq)
    ↓
출력: unmapped BAM (uBAM) 파일
```

**왜 하나요?**
- FASTQ는 단순 텍스트 파일 → BAM은 메타데이터(샘플명, read group 정보 등)를 포함할 수 있는 표준 포맷
- 이후 모든 처리 단계에서 샘플 정보를 추적하기 위함

---

### **Step 2: Contamination 리소스 준비**
**도구**: bedtools v2.27.1

```
전체 contamination 파일들
    ↓
Exome 타겟 영역만 추출
    ↓
subset된 contamination 파일들
```

**왜 하나요?**
- 전장 유전체용 contamination 파일은 너무 큼
- Exome은 특정 영역만 시퀀싱하므로, 그 영역만 포함된 파일로 만들어서 분석 속도 향상

---

### **Step 3: Quality Control (사전 QC)**
**도구**: Picard CollectQualityYieldMetrics

```
uBAM 파일
    ↓
품질 점검 (총 리드 수, 품질 점수 등)
    ↓
QC metrics 파일
```

**왜 하나요?**
- 시퀀싱 데이터가 정상적으로 생성되었는지 확인
- 문제가 있는 샘플 조기 발견

---

### **Step 4: Alignment (정렬)**
**도구**: BWA-MEM v0.7.15

```
uBAM (정렬되지 않은 리드들)
    ↓
GRCh38 reference genome에 매핑
    ↓
aligned BAM (리드들이 유전체 위치에 매핑됨)
```

**예시로 설명:**
- 리드 서열: ATCGATCGATCG
- 이게 chromosome 1의 어디에 해당하는지 찾아서 위치 정보 부여
- 예: chr1:12345-12356

**왜 하나요?**
- 변이를 찾으려면 리드가 유전체의 어디서 나왔는지 알아야 함

---

### **Step 5: Merge Alignment**
**도구**: Picard MergeBamAlignment

```
aligned BAM + original uBAM
    ↓
메타데이터 병합
    ↓
complete aligned BAM
```

**왜 하나요?**
- 정렬 과정에서 손실될 수 있는 원본 uBAM의 메타데이터 보존
- 품질 점수, read group 정보 등을 다시 합침

---

### **Step 6: QC (정렬 후)**
**도구**: Picard CollectMultipleMetrics

```
aligned BAM
    ↓
여러 품질 지표 수집
    ↓
alignment metrics 파일들
```

**지표 예시:**
- 얼마나 많은 리드가 제대로 매핑되었나?
- insert size 분포는?
- GC content는?

---

### **Step 7: Mark Duplicates (중복 표시)**
**도구**: Picard MarkDuplicates v2.26.10

```
aligned BAM
    ↓
중복 리드 찾기 (PCR 증폭으로 생긴 복제본)
    ↓
marked BAM (중복은 표시만, 삭제하지 않음)
```

**왜 중복이 생기나요?**
- PCR 증폭 과정에서 같은 DNA 조각이 여러 번 복사됨
- 이걸 각각 다른 리드로 착각하면 변이 빈도가 부풀려짐

**예시:**
```
진짜 리드 1개: ATCG... (변이 A→T 있음)
↓ PCR 증폭
복제된 리드 3개: ATCG... (똑같이 A→T 있음)

→ 중복 표시 안 하면: 변이가 4번 관찰된 것으로 잘못 계산
→ 중복 표시 하면: 원본 1개만 카운트
```

---

### **Step 8: Sort (정렬)**
**도구**: Picard SortSam

```
BAM (순서가 섞여있음)
    ↓
좌표 순서로 정렬 (chr1:1, chr1:2, ..., chr2:1, ...)
    ↓
sorted BAM
```

**왜 하나요?**
- 이후 분석 도구들이 정렬된 BAM을 요구함
- 인덱싱을 위해 필수

---

### **Step 9: Contamination 체크**
**도구**: VerifyBamID v1.0.1

```
sorted BAM
    ↓
샘플 간 오염도 추정
    ↓
contamination estimate (FREEMIX 값)
```

**왜 하나요?**
- 샘플 준비 과정에서 다른 샘플이 섞일 수 있음
- 오염도가 높으면 변이 호출 정확도가 떨어짐

**예시:**
- FREEMIX = 0.01 → 1% 오염 (괜찮음)
- FREEMIX = 0.10 → 10% 오염 (문제 있음)

---

### **Step 10: Base Quality Score Recalibration (BQSR) - Part 1**
**도구**: GATK BaseRecalibrator v4.3.0.0

```
sorted BAM + known variants (dbSNP, Mills indels)
    ↓
실제 에러 패턴 학습
    ↓
recalibration table
```

**무슨 뜻인가요?**
시퀀서가 각 염기에 부여한 품질 점수(Q score)가 **실제 에러율과 맞지 않을 수 있음**

**예시:**
```
시퀀서가 준 점수: Q30 (에러율 0.1% 예상)
실제 에러율: 1% (10배나 높음!)

→ BQSR이 이걸 보정해줌
```

**어떻게 보정하나요?**
- Known variants (dbSNP)와 비교
- dbSNP에 없는데 다른 염기로 읽힌 것 = 에러일 가능성 높음
- 어떤 상황에서 에러가 많이 나는지 패턴 학습
  * 리드의 앞쪽/뒤쪽
  * 특정 염기 조합
  * 특정 machine cycle

---

### **Step 11: BQSR - Part 2 (적용)**
**도구**: GATK ApplyBQSR v4.3.0.0

```
sorted BAM + recalibration table
    ↓
품질 점수 재조정
    ↓
recalibrated BAM
```

**결과:**
- 과대평가된 품질 점수는 낮춤
- 과소평가된 품질 점수는 높임
- 변이 호출의 정확도 향상

---

### **Step 12: BAM 병합**
**도구**: Picard GatherBamFiles

```
여러 조각으로 나뉜 recalibrated BAM들
    ↓
하나로 합치기
    ↓
최종 recalibrated BAM
```

**왜 여러 조각이 있나요?**
- 병렬 처리를 위해 유전체를 여러 영역으로 나눠서 BQSR 수행
- 이제 다시 합침

---

### **Step 13: Exome QC Metrics**
**도구**: Picard CollectHsMetrics

```
recalibrated BAM + exome target intervals
    ↓
Exome 특화 품질 지표 수집
    ↓
HS metrics
```

**지표 예시:**
- Target region의 coverage는? (평균 몇 배로 읽혔나?)
- On-target ratio는? (타겟 영역을 얼마나 잘 포착했나?)

**좋은 Exome 데이터:**
- Mean target coverage: 100X 이상
- % selected bases (on-target): 70% 이상

---

### **Step 14: BAM → CRAM 변환**
**도구**: samtools v1.11

```
recalibrated BAM (큰 파일)
    ↓
압축
    ↓
CRAM (작은 파일, 보관용)
```

**왜 하나요?**
- BAM: ~100GB
- CRAM: ~30GB (reference genome 기반 압축)
- 저장 공간 절약

---

### **Step 15: Variant Calling (변이 호출) - GVCF 생성**
**도구**: GATK HaplotypeCaller v4.6.1.0

```
recalibrated BAM
    ↓
변이 찾기 (SNP, Indel)
    ↓
GVCF 파일
```

**GVCF가 뭔가요?**
- **VCF**: Variant Call Format (변이만 기록)
- **GVCF**: Genomic VCF (변이 + 변이 없는 곳도 기록)

**왜 GVCF를 만드나요?**
```
샘플 A: chr1:1000 위치에 변이 없음 (A/A, 깊이 30X)
샘플 B: chr1:1000 위치에 변이 없음 (A/A, 깊이 5X)

나중에 두 샘플을 함께 분석할 때:
- GVCF 있으면: "B는 깊이가 낮아서 변이 못 찾은 거구나" → 정확한 판단
- GVCF 없으면: "둘 다 변이 없네?" → 부정확
```

**무엇을 찾나요?**
- **SNP** (Single Nucleotide Polymorphism): 한 염기 변이
  * Reference: A
  * Sample: T
  * → A→T SNP

- **Indel** (Insertion/Deletion): 삽입/삭제
  * Reference: ATCG
  * Sample: A-CG (T 삭제)
  * → 1bp deletion

---

### **Step 16: GVCF Reblocking (선택적)**
**도구**: GATK ReblockGVCF v4.6.1.0

```
GVCF (매우 큰 파일)
    ↓
변이 없는 영역 압축
    ↓
reblocked GVCF (작은 파일)
```

**예시:**
```
원본 GVCF:
chr1:1000 A/A Q30
chr1:1001 A/A Q30
chr1:1002 A/A Q30
... (1000줄)

Reblocked GVCF:
chr1:1000-2000 A/A Q30 (1줄로 압축)
```

---

### **Step 17: GVCF 검증**
**도구**: GATK ValidateVariants, Picard CollectVariantCallingMetrics

```
GVCF
    ↓
형식 검증 + 통계 수집
    ↓
validation report + metrics
```

---

## ✅ Part 1 완료!
**결과물**: 172개 샘플 각각에 대한 GVCF 파일 (sample1.g.vcf.gz, sample2.g.vcf.gz, ...)

---

## 📋 Part 2: 공동 유전자형 결정 (Joint Genotyping)

### 🎯 목적: 172개 GVCF → 하나의 통합 VCF (모든 샘플의 변이 정보 포함)

---

### **Step 18: Sample Map 생성**

```
샘플명    GVCF 파일 경로
sample1   /path/to/sample1.g.vcf.gz
sample2   /path/to/sample2.g.vcf.gz
...
sample172 /path/to/sample172.g.vcf.gz
```

**왜 하나요?**
- 172개 파일을 하나씩 지정할 수 없으니 리스트 파일 생성

---

### **Step 19: 샘플 이름 중복 체크**
**도구**: CheckSamplesUnique (GATK utility)

```
sample_map.txt
    ↓
중복된 샘플명 확인
    ↓
OK / ERROR
```

**왜 하나요?**
- 같은 이름의 샘플이 두 개 있으면 나중에 구분 불가능

---

### **Step 20: Interval Splitting (영역 분할)**
**도구**: GATK SplitIntervals v4.6.1.0

```
Exome target intervals (하나의 큰 파일)
    ↓
여러 조각으로 분할
    ↓
interval_1.list, interval_2.list, ... interval_N.list
```

**왜 하나요?**
- 병렬 처리를 위함
- 각 interval을 독립적으로 처리하면 훨씬 빠름

**예시:**
```
전체: chr1-chr22, chrX, chrY
↓ 분할
조각1: chr1:1-1000000
조각2: chr1:1000001-2000000
조각3: chr2:1-1000000
...
```

---

### **Step 21: GenomicsDB Import**
**도구**: GATK GenomicsDBImport v4.6.1.0

```
172개 GVCF + interval
    ↓
해당 interval의 데이터만 추출하여 데이터베이스화
    ↓
GenomicsDB workspace
```

**GenomicsDB가 뭔가요?**
- 여러 샘플의 GVCF를 효율적으로 저장하는 데이터베이스
- 열 기반 저장: 같은 위치의 모든 샘플 데이터를 함께 저장

**예시:**
```
chr1:1000 위치에서
- sample1: A/A
- sample2: A/T
- sample3: T/T
- ...
- sample172: A/A

→ 이 정보를 한 곳에 모아서 저장
```

**왜 필요한가요?**
- 172개 GVCF 파일을 매번 열어서 읽으면 너무 느림
- GenomicsDB는 빠른 접근 가능

---

### **Step 22: Joint Genotyping**
**도구**: GATK GenotypeGVCFs v4.6.1.0

```
GenomicsDB workspace (interval별)
    ↓
모든 샘플을 함께 고려하여 변이 재평가
    ↓
multi-sample VCF (interval별)
```

**왜 다시 평가하나요?**

**예시 1: 희귀 변이가 여러 샘플에서 발견될 때**
```
개별 분석 시:
- sample1: chr1:1000 A→T, 깊이 5X → "증거 부족, 변이 아님"
- sample2: chr1:1000 A→T, 깊이 6X → "증거 부족, 변이 아님"
- sample3: chr1:1000 A→T, 깊이 5X → "증거 부족, 변이 아님"

공동 분석 시:
- "3명 모두 같은 변이를 가지고 있네? → 진짜 변이다!"
```

**예시 2: Reference confidence**
```
sample1: chr1:2000, 깊이 50X, 변이 없음 → A/A (확신)
sample2: chr1:2000, 깊이 3X, 변이 없음 → A/A? (불확실)

→ sample2는 ./. (missing)으로 표시될 수 있음
```

**출력:**
- 각 interval마다 하나의 VCF 생성
- 모든 샘플의 정보가 포함됨

---

### **Step 23: Hard Filtering (1차 필터링)**
**도구**: GATK VariantFiltration v4.6.1.0

```
multi-sample VCF
    ↓
명백히 나쁜 변이 필터링
    ↓
filtered VCF
```

**어떤 변이를 걸러내나요?**
- **ExcessHet > 54.69**: Hardy-Weinberg 평형에서 너무 벗어남
  * 예상: heterozygote 50%, homozygote 25%/25%
  * 실제: heterozygote 90% → 뭔가 이상함 (기술적 오류일 가능성)

- **OUTSIDE_OF_TARGETS**: Exome 타겟 영역 밖의 변이
  * SureSelect V6에 포함되지 않은 영역
  * 캡처 효율이 낮아서 신뢰도 떨어짐

---

### **Step 24: Sites-Only VCF 생성**
**도구**: GATK MakeSitesOnlyVcf v4.6.1.0

```
filtered VCF (모든 샘플 genotype 포함)
    ↓
위치 정보만 추출 (genotype 제거)
    ↓
sites-only VCF
```

**왜 만드나요?**
- VQSR 학습에는 변이 위치만 필요함
- genotype 정보는 불필요하고 파일만 크게 만듦

**예시:**
```
원본 VCF:
chr1  1000  A  T  QUAL=30  GT: 0/1, 0/0, 1/1, ... (172개 샘플)

Sites-only VCF:
chr1  1000  A  T  QUAL=30  (위치 정보만)
```

---

### **Step 25: VCF 병합 (sites-only)**
**도구**: GATK GatherVcfsCloud v4.6.1.0

```
sites-only VCF (interval별)
    ↓
하나로 합치기
    ↓
merged sites-only VCF
```

---

### **Step 26: VQSR - SNP 모델 학습**
**도구**: GATK SNPsVariantRecalibratorCreateModel v4.6.1.0

```
merged sites-only VCF + training resources (HapMap, OMNI, 1000G)
    ↓
좋은 SNP vs 나쁜 SNP 구별하는 모델 학습
    ↓
VQSR model
```

**어떻게 학습하나요?**

**Training resources (truth sets):**
- **HapMap 3.3**: 매우 신뢰할 수 있는 SNP 세트
- **OMNI 2.5**: 검증된 SNP
- **1000 Genomes**: 많은 샘플에서 확인된 SNP

**학습 과정:**
```
좋은 SNP의 특징 (HapMap에 있는 것들):
- QualByDepth (QD): 25
- MappingQuality (MQ): 60
- ReadPosRankSum: 0
- ...

나쁜 SNP의 특징 (training set에 없고 이상한 것들):
- QD: 5
- MQ: 20
- ReadPosRankSum: -5
- ...

→ 머신러닝으로 구별 모델 생성
```

---

### **Step 27: VQSR - SNP 모델 적용** 
**도구**: GATK SNPsVariantRecalibrator v4.6.1.0 (scatter)

```
sites-only VCF (interval별) + VQSR model
    ↓
각 SNP에 점수 부여
    ↓
recalibration file + tranches
```

**각 변이에 VQSLOD 점수 부여:**
- VQSLOD > 0: 진짜 변이일 가능성 높음
- VQSLOD < 0: 거짓 양성일 가능성 높음

**Tranches (민감도 수준):**
```
99.9% 민감도: VQSLOD > 5.0
99.7% 민감도: VQSLOD > 3.0  ← 이걸 선택
99.0% 민감도: VQSLOD > 1.0
90.0% 민감도: VQSLOD > -2.0
```

**99.7% 민감도 의미:**
- 진짜 변이의 99.7%를 통과시킴
- 대신 일부 거짓 양성도 포함됨 (트레이드오프)

---

### **Step 28: VQSR - Indel 모델 학습 및 적용**
**도구**: GATK IndelsVariantRecalibrator v4.6.1.0

```
merged sites-only VCF + indel training resources (Mills, Axiom)
    ↓
Indel 모델 학습 및 적용
    ↓
indel recalibration file + tranches
```

**Training resources:**
- **Mills**: gold standard indels
- **Axiom Exome Plus**: 검증된 indels

**필터 수준: 95.0% 민감도**
- SNP보다 낮은 이유: indel은 호출이 더 어려움

---

### **Step 29: VQSR 적용 - 전체 VCF에**
**도구**: GATK ApplyVQSR v4.6.1.0

```
원본 multi-sample VCF (genotype 포함) + recalibration files
    ↓
1단계: Indel 필터 적용
    ↓
2단계: SNP 필터 적용
    ↓
VQSR-filtered VCF
```

**필터 결과:**
```
변이 예시:
chr1  1000  A→T  VQSLOD=5.2  PASS
chr1  2000  A→G  VQSLOD=2.1  VQSRTrancheSNP99.70to99.90
chr1  3000  C→T  VQSLOD=-1.5  FILTER
```

- **PASS**: 고품질 변이
- **VQSRTrancheSNP99.70to99.90**: 중간 품질
- **FILTER**: 저품질 (분석에서 제외)

---

### **Step 30: VCF 최종 병합** (small callset인 경우)
**도구**: GATK GatherVcfsCloud v4.6.1.0

```
filtered VCF (interval별)
    ↓
하나로 합치기
    ↓
최종 VCF 파일
```

**언제 병합하나요?**
- Small callset (<1000 샘플): 병합
- Large callset (>1000 샘플): interval별로 유지 (파일이 너무 커서)

**우리 경우: 172 샘플 → Small callset → 병합함**

---

### **Step 31: Quality Control Metrics**
**도구**: Picard CollectVariantCallingMetrics v2.26.10

```
최종 VCF + dbSNP + target intervals
    ↓
변이 호출 품질 지표 수집
    ↓
metrics 파일
```

**어떤 지표를 보나요?**

1. **Ti/Tv ratio** (Transition/Transversion ratio)
   ```
   Transition: A↔G, C↔T (비슷한 구조)
   Transversion: A↔C, A↔T, G↔C, G↔T (다른 구조)
   
   기대: Ti/Tv ≈ 2.0-2.1 (exome)
   실제: Ti/Tv = 2.05 → 좋음!
   ```

2. **Het/Hom ratio** (Heterozygote/Homozygote ratio)
   ```
   기대: Het/Hom ≈ 1.5-2.0
   ```

3. **Novel variants %** (dbSNP에 없는 변이 비율)
   ```
   기대: <5% (대부분 변이는 이미 알려짐)
   ```

4. **Insertions/Deletions ratio**
   ```
   기대: Ins/Del ≈ 1.0
   ```

---

### **Step 32: Fingerprinting (샘플 신원 확인)**
**도구**: GATK CrosscheckFingerprints v4.6.1.0

```
GVCF + VCF + haplotype database
    ↓
각 샘플 간 유전적 일치도 확인
    ↓
fingerprint metrics
```

**무엇을 확인하나요?**
- 같은 샘플의 GVCF와 VCF가 일치하는가?
- 샘플 간 swap이 없는가?

**예시:**
```
sample1의 GVCF vs sample1의 VCF genotype
→ LOD score = 50 (완벽히 일치)

sample1 vs sample2
→ LOD score = -10 (다른 사람)

만약 sample1 GVCF vs sample2 VCF
→ LOD score = 50 (일치)
→ 문제! 샘플 라벨이 바뀐 것!
```

---

### **Step 33: 최종 검증**
**도구**: GATK ValidateVariants

```
최종 VCF
    ↓
VCF 형식 검증
    ↓
validation report
```

**검증 내용:**
- VCF 파일 형식이 표준에 맞는가?
- 모든 필드가 올바른가?
- Reference allele이 reference genome과 일치하는가?

---

## ✅ Part 2 완료!

**최종 결과물:**
- **최종 VCF 파일**: 172개 샘플의 모든 고품질 변이 정보
  ```
  callset_name.vcf.gz (예: <callset_name>.vcf.gz)
  ```

**VCF 파일 구조:**
```
#CHROM  POS  ID       REF  ALT  QUAL  FILTER  INFO  FORMAT  sample1  sample2  ...  sample172
chr1    1000 rs123    A    T    100   PASS    ...   GT:DP   0/1:30   0/0:25   ...  1/1:40
chr1    2000 .        C    G    50    PASS    ...   GT:DP   0/0:20   0/1:15   ...  0/0:18
...
```

- **Genotype (GT)**:
  * 0/0: homozygous reference (AA)
  * 0/1: heterozygous (AT)
  * 1/1: homozygous alternate (TT)
  * ./.: missing (판단 불가)

- **Depth (DP)**: 해당 위치의 read 깊이

---

## 🎯 (Optional) Part 3: Annotation

### **Step 34: VEP Annotation**
**도구**: Ensembl VEP v113

```
VCF (변이 위치 정보만)
    ↓
각 변이의 기능적 영향 예측
    ↓
annotated VCF
```

**어떤 정보를 추가하나요?**

**예시 변이: chr1:12345 A→T**

1. **어느 유전자?** → TP53 gene
2. **어느 전사체?** → ENST00000269305.8
3. **어떤 영향?**
   - Exonic (exon 내부)
   - Missense variant (아미노산 변경)
   - p.Arg248Trp (248번째 아미노산 Arg → Trp)
   - SIFT score: 0.01 (해로움 예측)
   - PolypPhen: 0.98 (해로움 예측)

4. **빈도 정보:**
   - gnomAD: 0.0001 (0.01%, 매우 희귀)
   - 1000 Genomes: 0.0005

5. **임상적 의미:**
   - ClinVar: Pathogenic (병원성)
   - COSMIC: 암에서 자주 발견됨

---

## 📊 최종 정리

### 전체 파이프라인 요약

```
시작: FASTQ 파일 (원시 시퀀싱 데이터)
    ↓
[Part 1: 개별 샘플 처리] × 172회
    • FASTQ → BAM
    • Alignment (BWA-MEM)
    • 중복 제거 (MarkDuplicates)
    • 품질 보정 (BQSR)
    • 변이 호출 (HaplotypeCaller)
    ↓
중간: 172개 GVCF 파일
    ↓
[Part 2: 공동 분석]
    • GenomicsDB Import
    • Joint Genotyping (GenotypeGVCFs)
    • VQSR (머신러닝 기반 필터링)
    • QC & Validation
    ↓
최종: 1개 VCF 파일 (모든 샘플의 고품질 변이)
    ↓
[Part 3: Annotation] (선택적)
    • VEP
    ↓
완성: Annotated VCF (분석 준비 완료)
```

---

## 🔑 핵심 개념 정리

### 1. **왜 GVCF?**
→ 나중에 공동 분석할 때 "변이 없음"과 "데이터 없음"을 구별하기 위해

### 2. **왜 Joint Genotyping?**
→ 여러 샘플을 함께 보면 개별로 볼 때 놓친 변이를 찾을 수 있음

### 3. **왜 VQSR?**
→ 단순 임계값 필터링보다 머신러닝이 더 정확함
→ 변이의 여러 특성을 종합적으로 고려

### 4. **왜 BQSR?**
→ 시퀀서의 품질 점수가 부정확할 수 있음
→ 실제 에러 패턴을 학습해서 보정

### 5. **왜 MarkDuplicates?**
→ PCR 증폭으로 생긴 복제본을 걸러내서 변이 빈도를 정확히 측정

---

## 📈 데이터 흐름 (크기)

```
1개 샘플 기준:

FASTQ (paired-end)
  ↓ 10-20 GB
uBAM
  ↓ 15-25 GB
aligned BAM
  ↓ 30-50 GB (정렬 + 중복 표시)
sorted marked BAM
  ↓ 30-50 GB
recalibrated BAM
  ↓ 10-15 GB (압축)
CRAM (보관용)
  ↓ 5-10 GB
GVCF
  ↓ 1-2 GB

× 172 샘플 = 172-344 GB GVCF
    ↓
Joint calling VCF: 10-20 GB
```

---

## 🕐 소요 시간 (대략적 예상)

```
1개 샘플 Part 1:
- Alignment: 2-4시간
- BQSR: 1-2시간
- HaplotypeCaller: 4-8시간
총: 약 10-20시간

172개 샘플 (병렬 처리):
- Part 1 전체: 1-2일

Part 2 (Joint Genotyping):
- GenomicsDB Import: 4-8시간
- GenotypeGVCFs: 8-12시간
- VQSR: 2-4시간
총: 약 1-2일

전체: 3-4일
```

---

**이제 전체 과정이 이해되셨나요?** 😊

각 단계가 왜 필요한지, 무엇을 하는지 명확해지셨기를 바랍니다!

