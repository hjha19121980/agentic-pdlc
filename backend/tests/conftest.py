import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="pdlc_test_")
os.environ["PDLC_DB_PATH"] = os.path.join(_tmp, "t.db")
os.environ["ANTHROPIC_API_KEY"] = ""   # force simulated mode
os.environ["PDLC_API_KEY"] = ""
