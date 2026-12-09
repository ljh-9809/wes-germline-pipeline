#!/usr/bin/env python3
"""fastq 와 uBAM 의 샘플 짝이 맞는지 점검한다.

사용법:
    ./fastq_to_ubam_check_samples.py --ubam-dir UBAM_DIR FASTQ_DIR [FASTQ_DIR ...]
                                     [--strip-prefix PREFIX ...]
                                     [--expected N] [-o all_samples.txt]

fastq 는 <sample>_1.fastq.gz / <sample>_2.fastq.gz 명명을 가정한다.
uBAM 파일명에 코호트 접두어가 붙어 있으면 --strip-prefix 로 떼서 비교한다.
"""
import argparse
import os
import sys


def fastq_samples(directory):
    out = set()
    for f in os.listdir(directory):
        if f.endswith("_1.fastq.gz"):
            out.add(f[: -len("_1.fastq.gz")])
        elif f.endswith("_2.fastq.gz"):
            out.add(f[: -len("_2.fastq.gz")])
    return out


def ubam_samples(directory, strip_prefixes=()):
    out = set()
    for f in os.listdir(directory):
        if not f.endswith(".unmapped.bam"):
            continue
        name = f[: -len(".unmapped.bam")]
        for p in strip_prefixes:
            if name.startswith(p):
                name = name[len(p):]
                break
        out.add(name)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fastq_dirs", nargs="+", help="fastq 디렉토리 (여러 개 가능)")
    ap.add_argument("--ubam-dir", required=True, help="생성된 uBAM 디렉토리")
    ap.add_argument("--strip-prefix", action="append", default=[],
                    help="uBAM 파일명에서 떼어낼 접두어 (반복 지정 가능)")
    ap.add_argument("--expected", type=int, default=None, help="기대 샘플 수 (선택)")
    ap.add_argument("-o", "--output", default="all_samples.txt", help="비교표 출력 경로")
    a = ap.parse_args(argv)

    fq = set()
    for d in a.fastq_dirs:
        s = fastq_samples(d)
        print(f"[fastq] {d}: {len(s)}")
        fq |= s

    ub = ubam_samples(a.ubam_dir, tuple(a.strip_prefix))
    print(f"[ubam ] {a.ubam_dir}: {len(ub)}")

    missing = sorted(fq - ub)
    orphan = sorted(ub - fq)
    print(f"\n총 FASTQ 샘플: {len(fq)} / uBAM 샘플: {len(ub)}")
    if a.expected is not None:
        print(f"기대 샘플 수: {a.expected} (차이 {len(fq) - a.expected:+d})")
    if missing:
        print(f"\nuBAM 없음 ({len(missing)}):")
        for s in missing:
            print(f"  {s}")
    if orphan:
        print(f"\nfastq 없는 uBAM ({len(orphan)}):")
        for s in orphan:
            print(f"  {s}")
    if not missing and not orphan:
        print("\n짝이 전부 맞는다.")

    with open(a.output, "w") as f:
        f.write("Sample\tFASTQ_exists\tUBAM_exists\n")
        for s in sorted(fq | ub):
            f.write(f"{s}\t{'Yes' if s in fq else 'No'}\t{'Yes' if s in ub else 'No'}\n")
    print(f"\n비교표: {a.output}")
    return 1 if missing else 0


def _selftest():
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d:
        fqd, ubd = pathlib.Path(d, "fq"), pathlib.Path(d, "ub")
        fqd.mkdir(); ubd.mkdir()
        for n in ("A", "B"):
            (fqd / f"{n}_1.fastq.gz").touch()
            (fqd / f"{n}_2.fastq.gz").touch()
        (ubd / "COHORT_A.unmapped.bam").touch()
        assert fastq_samples(fqd) == {"A", "B"}
        assert ubam_samples(ubd, ("COHORT_",)) == {"A"}
        assert ubam_samples(ubd) == {"COHORT_A"}
    print("selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        sys.exit(main())
