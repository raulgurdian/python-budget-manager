"""Enable `python -m budget_manager`.

With a command (analyze / export / check) run the pandas analysis;
with no arguments open the Release 1 interactive menu.
"""
import sys

if len(sys.argv) > 1:
    from .analysis_cli import run
    sys.exit(run(sys.argv[1:]))
else:
    from .cli import main
    main()
