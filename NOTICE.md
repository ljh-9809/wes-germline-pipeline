# 출처 및 라이선스

이 레포의 WDL 파일은 Broad Institute 의 공개 파이프라인에서 가져온 사본이다. 저작권과 라이선스는 원저작자(Broad Institute)에 있으며, 원본은 **BSD 3-Clause License** 로 배포된다.

| 디렉토리 | 출처 | 원본 |
|---|---|---|
| `pipeline/wdl-single-sample/` | WARP `ExomeGermlineSingleSample` v3.2.3 + 의존 tasks/structs | https://github.com/broadinstitute/warp |
| `pipeline/wdl/JointGenotyping*.wdl`, `JointVcfFiltering.wdl` | WARP `JointGenotyping` v1.7.2 | https://github.com/broadinstitute/warp |
| `pipeline/wdl/GenerateSampleMap.wdl` | GATK utility WDLs (`generate-sample-map`) | https://github.com/gatk-workflows/utility-wdls |
| `pipeline/wdl-fastq-to-ubam/` | Broad `seq-format-conversion` | https://github.com/gatk-workflows/seq-format-conversion |

WARP release: **2024-11-04** (버전표 원본: `pipeline/warp_pipeline_versions.txt`). 최신판이 필요하면 위 원본 저장소에서 받을 것.

`pipeline/scripts/`, `pipeline/templates/`, `docs/`, `README.md`, `METHODS.md`, `CLAUDE.md` 는 이 레포에서 작성한 글루 코드와 문서다.

이 레포에는 환자 데이터나 샘플 식별정보가 포함되어 있지 않다.
