#!/usr/bin/env python3
"""Build config.toml from the example, injecting the two repo secrets from env.
Keys are never printed. Fails loudly if a secret is absent."""
import os, re, sys

src, dst = sys.argv[1], sys.argv[2]
pexels = os.environ.get("PEXELS_API_KEY", "").strip()
gemini = os.environ.get("GEMINI_API_KEY", "").strip()
if not pexels or not gemini:
    sys.exit("missing PEXELS_API_KEY or GEMINI_API_KEY in env")

text = open(src, encoding="utf-8").read()
text = re.sub(r"^pexels_api_keys\s*=\s*\[[^\]]*\]", 'pexels_api_keys = ["%s"]' % pexels,
              text, count=1, flags=re.M)
text = re.sub(r'^llm_provider\s*=\s*".*?"', 'llm_provider = "gemini"', text, count=1, flags=re.M)
# the LLM api_key is the first top-level `api_key = ""` after the [app] section
text = re.sub(r'^api_key\s*=\s*""', 'api_key = "%s"' % gemini, text, count=1, flags=re.M)
open(dst, "w", encoding="utf-8").write(text)
assert pexels in text and gemini in text
print("config.toml written; keys injected from env (not echoed)")
