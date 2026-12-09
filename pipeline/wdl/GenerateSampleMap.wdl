version 1.0

task GenerateSampleMapFile {
  input {
    Array[String] sample_names
    Array[File] file_paths
    String outfile
  }
  
  command <<<
    python <<CODE
import sys
sample_names = ~{sample_names}
file_paths = [str(f) for f in ~{file_paths}]
if len(sample_names) != len(file_paths):
    print("Mismatch between sample names and file paths", file=sys.stderr)
    sys.exit(1)
with open("~{outfile}", "w") as f:
    for name, path in zip(sample_names, file_paths):
        f.write(f"{name}\t{path}\n")
CODE
  >>>
  
  runtime {
    docker: "python:3.8-slim"
    memory: "2 GB"
    cpu: 1
    disks: "local-disk 10 HDD"
  }
  
  output {
    File sample_map = outfile
  }
}
