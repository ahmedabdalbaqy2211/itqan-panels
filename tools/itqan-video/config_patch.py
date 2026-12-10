#!/usr/bin/env python3
"""Build config.toml from the example, injecting the two repo secrets from env.
Keys are never printed. Fails loudly if a secret is absent.

Fields set (verified against config.example.toml):
  pixabay_api_keys  -> material provider (cli: --video-source pixabay)
  llm_provider      -> "gemini"
  gemini_api_key    -> the LLM key (NOT [app].api_key, which is the local API auth key)
"""
import os, re, sys

src, dst = sys.argv[1], sys.argv[2]
pixabay = os.environ.get("PIXABAY_API_KEY", "").strip()
gemini = os.environ.get("GEMINI_API_KEY", "").strip()
if not pixabay or not gemini:
    sys.exit("missing PIXABAY_API_KEY or GEMINI_API_KEY in env")

text = open(src, encoding="utf-8").read()

text, n1 = re.subn(r"^pixabay_api_keys\s*=\s*\[[^\]]*\]",
                   'pixabay_api_keys = ["%s"]' % pixabay, text, count=1, flags=re.M)
text, n2 = re.subn(r'^llm_provider\s*=\s*".*?"',
                   'llm_provider = "gemini"', text, count=1, flags=re.M)
text, n3 = re.subn(r'^gemini_api_key\s*=\s*""',
                   'gemini_api_key = "%s"' % gemini, text, count=1, flags=re.M)

if (n1, n2, n3) != (1, 1, 1):
    sys.exit("field replacement failed: pixabay=%d provider=%d gemini=%d" % (n1, n2, n3))
# the local API auth key must stay empty; the LLM key must not land there
assert re.search(r"^api_key\s*=\s*\"\"", text, flags=re.M), "app api_key was touched"
open(dst, "w", encoding="utf-8").write(text)
print("config.toml written; pixabay + gemini injected (not echoed)")
