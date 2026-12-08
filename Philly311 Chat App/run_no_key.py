"""Instructor entry point: disable optional hosted AI for this process only."""
import os
os.environ.pop("OPENAI_API_KEY", None)
os.environ.pop("OPENAI_MODEL", None)
import server
if __name__ == "__main__":
    server.main()
