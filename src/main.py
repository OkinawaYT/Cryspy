USAGE = """anl-cryspy: CrySPY wrapper

subcommands:
  generate   structure search backend (DFTCommon structsearch contract); see --help
  update     update csp-cryspy in the canonical venv (--check to only report)
  jobscript  emit a scheduler job script (--cluster systemB|systemC, --mail ADDR)

batch runner (not a subcommand): python src/run_cryspy.py  (reads input.json)
"""


def main():
    print(USAGE, end="")


if __name__ == "__main__":
    main()
