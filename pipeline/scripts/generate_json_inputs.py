#!/usr/bin/env python3
import os
import json

# 환경에 맞게 바꿔 쓸 것: WES 리소스 루트
WES_ROOT = os.environ.get("WES_ROOT", os.path.expanduser("~/wes"))

# 기본 설정
sample_list_file = os.environ.get("SAMPLE_LIST", "sample_list.txt")
output_dir = os.environ.get("OUT_DIR", "json_inputs")

if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 원하는 기본 CPU 코어 수 지정(예: 8)
cpu_default_value = int(os.environ.get("CPU_CORES", "8"))

# 공통 parameter
references = {
    "contamination_sites_ud": f"{WES_ROOT}/gatk_dir/contamination_sites/1000g.phase3.100k.b38.vcf.gz.dat.UD",
    "contamination_sites_bed": f"{WES_ROOT}/gatk_dir/contamination_sites/1000g.phase3.100k.b38.vcf.gz.dat.bed",
    "contamination_sites_mu": f"{WES_ROOT}/gatk_dir/contamination_sites/1000g.phase3.100k.b38.vcf.gz.dat.mu",
    "calling_interval_list": f"{WES_ROOT}/gatk_dir/exome_calling_regions.v1.interval_list",
    "evaluation_interval_list": f"{WES_ROOT}/gatk_dir/exome_evaluation_regions.v1.interval_list",
    "haplotype_database_file": f"{WES_ROOT}/gatk_dir/Homo_sapiens_assembly38.haplotype_database.txt",
    "reference_fasta": {
        "ref_dict": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.dict",
        "ref_fasta": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta",
        "ref_fasta_index": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.fai",
        "ref_alt": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.64.alt",
        "ref_sa": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.64.sa",
        "ref_amb": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.64.amb",
        "ref_bwt": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.64.bwt",
        "ref_ann": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.64.ann",
        "ref_pac": f"{WES_ROOT}/gatk_dir/ref/Homo_sapiens_assembly38.fasta.64.pac"
    },
    "known_indels_sites_vcfs": [
        f"{WES_ROOT}/gatk_dir/Mills_and_1000G_gold_standard.indels.hg38.vcf.gz",
        f"{WES_ROOT}/gatk_dir/Homo_sapiens_assembly38.known_indels.vcf.gz"
    ],
    "known_indels_sites_indices": [
        f"{WES_ROOT}/gatk_dir/Mills_and_1000G_gold_standard.indels.hg38.vcf.gz.tbi",
        f"{WES_ROOT}/gatk_dir/Homo_sapiens_assembly38.known_indels.vcf.gz.tbi"
    ],
    "dbsnp_vcf": f"{WES_ROOT}/gatk_dir/Homo_sapiens_assembly38.dbsnp138.vcf",
    "dbsnp_vcf_index": f"{WES_ROOT}/gatk_dir/Homo_sapiens_assembly38.dbsnp138.vcf.idx"
}

# 기타 설정
scatter_settings = {"haplotype_scatter_count": 3, "break_bands_at_multiples_of": 0}
# capture kit 에 맞게 바꿀 것 (kit 이 다르면 HsMetrics 가 틀어진다)
target_interval_list = os.environ.get("TARGET_INTERVALS", f"{WES_ROOT}/interval_list/target.interval_list")
bait_interval_list = os.environ.get("BAIT_INTERVALS", f"{WES_ROOT}/interval_list/bait.interval_list")
bait_set_name = os.environ.get("BAIT_SET_NAME", "CHANGEME_bait_set")
papi_settings = {"preemptible_tries": 3, "agg_preemptible_tries": 3}
cloud_provider = "gcp"

# JSON 생성
with open(sample_list_file, "r") as f:
    for line in f:
        if line.strip() == "":
            continue
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        
        sample_name = parts[0]
        unmapped_bam = parts[1]
        
        json_dict = {
            "ExomeGermlineSingleSample.sample_and_unmapped_bams": {
                "sample_name": sample_name,
                "base_file_name": sample_name,
                "flowcell_unmapped_bams": [unmapped_bam],
                "final_gvcf_base_name": sample_name,
                "unmapped_bam_suffix": ".unmapped.bam"
            },
            "ExomeGermlineSingleSample.references": references,
            "ExomeGermlineSingleSample.scatter_settings": scatter_settings,
            "ExomeGermlineSingleSample.target_interval_list": target_interval_list,
            "ExomeGermlineSingleSample.bait_interval_list": bait_interval_list,
            "ExomeGermlineSingleSample.bait_set_name": bait_set_name,
            "ExomeGermlineSingleSample.papi_settings": papi_settings,
            "ExomeGermlineSingleSample.AggregatedBamQC.CollectReadgroupBamQualityMetrics.collect_gc_bias_metrics": False,
            "ExomeGermlineSingleSample.AggregatedBamQC.CollectAggregationMetrics.collect_gc_bias_metrics": False,
            "ExomeGermlineSingleSample.UnmappedBamToAlignedBam.CheckContamination.disable_sanity_check": True,
            "ExomeGermlineSingleSample.cloud_provider": cloud_provider,

            # 추가/수정: 워크플로우의 cpu_cores 입력 설정
            "ExomeGermlineSingleSample.cpu_cores": cpu_default_value
        }
        
        output_filename = os.path.join(output_dir, f"{sample_name}_input.json")
        with open(output_filename, "w") as out_f:
            json.dump(json_dict, out_f, indent=2)
        print(f"Generated JSON for sample {sample_name}: {output_filename}") 