#!/usr/bin/env python3
"""Build the directory plugins for Claude and for ChatGPT/Codex from one source.

Source (edit these):
  plugins/cog-second-brain/skills/        the skills, hand written
  plugins/cog-second-brain/README.md      the Claude listing text
  packaging/native/notes-folder.md        the block every skill shares
  packaging/native/notes-card.md          extra text for the block, only in the ChatGPT package
  packaging/native/listing.json           name, descriptions, links, prompts. "openai" replaces
                                          the shared values in the ChatGPT package

Generated (never edit):
  plugins/cog-second-brain/.claude-plugin/, LICENSE
  plugins-openai/cog-second-brain/        the ChatGPT and Codex package
  .agents/plugins/marketplace.json        the Codex marketplace file
  gemini-extension.json                   the Gemini CLI manifest for the whole repository
  dist/cog-second-brain-chatgpt.zip       the upload for the OpenAI portal (git-ignored)

Usage: packaging/native/build.py [--check]   --check writes nothing and exits 1 on drift.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAME = "cog-second-brain"
SRC = ROOT / "plugins" / NAME
OPENAI = ROOT / "plugins-openai" / NAME
PACK = ROOT / "packaging" / "native"
ZIP = ROOT / "dist" / f"{NAME}-chatgpt.zip"
START, END = "<!-- notes-folder:start -->", "<!-- notes-folder:end -->"

# The Claude directory policy review refuses or holds these in skill text.
BANNED = {
    "web address": r"https?://|www\.",
    "package or shell command": r"\b(npx|npm|pnpm|bunx|yarn|pipx?|pip3|uvx?|deno|brew|curl|wget|sudo|chmod|python3?|bash|zsh|git (clone|pull|push|commit))\b",
    "inline shell": r"!`",
    "shell variable": r"\$[A-Z_{(]",
    "path outside the plugin": r"\.\./|~/|\.(claude|agents|gemini)/|cog\.local\.yaml|(RESOLVER|AGENTS|CLAUDE|GEMINI)\.md|scripts/",
}


def dump(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def skill_files():
    return sorted(p for p in (SRC / "skills").rglob("*") if p.is_file())


def with_shared_block(text, block, path):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        sys.exit(f"{path}: needs exactly one notes-folder block")
    head, rest = text.split(START)
    return head + START + "\n" + block.strip() + "\n" + END + rest.split(END)[1]


def lint(errors, files):
    """Check the skill text as it ships, with the shared block already in place."""
    names = set()
    for path in skill_files():
        rel = path.relative_to(ROOT)
        if path.suffix != ".md":
            errors.append(f"{rel}: only Markdown files belong in the listed skills")
            continue
        text = files[path].decode() if path in files else path.read_text()
        shipped = {rel: text, (OPENAI / path.relative_to(SRC)).relative_to(ROOT): files[OPENAI / path.relative_to(SRC)].decode()}
        for where, content in shipped.items():
            for label, pattern in BANNED.items():
                for hit in re.finditer(pattern, content, re.IGNORECASE):
                    line = content.count("\n", 0, hit.start()) + 1
                    errors.append(f"{where}:{line}: {label}: {hit.group(0)!r}")
        if path.name == "SKILL.md":
            front = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: (.+)\n---\n", text)
            if not front:
                errors.append(f"{rel}: front matter must be exactly name and description")
            elif front.group(1) != path.parent.name:
                errors.append(f"{rel}: name does not match its folder")
            elif len(front.group(2)) > 1024:
                errors.append(f"{rel}: description is over 1024 characters")
            names.add(path.parent.name)
        for ref in re.findall(r"`(references/[^`]+)`", text):
            if not (path.parent / ref).is_file():
                errors.append(f"{rel}: missing {ref}")
    for folder in (SRC / "skills").iterdir():
        if folder.is_dir() and folder.name not in names:
            errors.append(f"{folder.relative_to(ROOT)}: no SKILL.md")


def outputs():
    """Every generated file as {path: bytes}."""
    info = json.loads((PACK / "listing.json").read_text())
    version = (ROOT / "COG-VERSION").read_text().strip()
    links = info["links"]
    common = {
        "name": NAME,
        "version": version,
        "description": info["description"],
        "author": {"name": "Huy Tieu", "url": "https://github.com/huytieu"},
        "homepage": links["website"],
        "repository": links["repository"],
        "license": "MIT",
        "keywords": info["keywords"],
    }
    block = (PACK / "notes-folder.md").read_text()
    openai_block = block.strip() + "\n\n" + (PACK / "notes-card.md").read_text()
    openai = {**info, **info["openai"]}
    out = {}
    for path in skill_files():
        data = path.read_bytes()
        if path.name == "SKILL.md":
            data = with_shared_block(path.read_text(), block, path.relative_to(ROOT)).encode()
            out[path] = data
            data = with_shared_block(path.read_text(), openai_block, path.relative_to(ROOT)).encode()
        out[OPENAI / path.relative_to(SRC)] = data
    out[SRC / ".claude-plugin" / "plugin.json"] = dump({
        **common,
        "displayName": info["displayName"],
        "privacyPolicyUrl": links["privacy"],
        "termsOfServiceUrl": links["terms"],
        "supportUrl": links["support"],
    })
    icon = (ROOT / ".claude-plugin" / "icon.png").read_bytes()
    out[SRC / ".claude-plugin" / "icon.png"] = icon
    license_text = (ROOT / "LICENSE").read_bytes()
    out[SRC / "LICENSE"] = license_text
    out[OPENAI / "LICENSE"] = license_text
    out[OPENAI / "assets" / "logo.png"] = icon
    out[OPENAI / "plugin.json"] = dump({
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        **common,
        "description": openai["description"],
        "extensions": {"com.openai": {
            "interface": {
                "displayName": info["displayName"],
                "shortDescription": openai["shortDescription"],
                "longDescription": openai["longDescription"],
                "developerName": "Huy Tieu",
                "category": "Productivity",
                "capabilities": openai["capabilities"],
                "websiteURL": links["website"],
                "supportURL": links["support"],
                "privacyPolicyURL": openai["server"] + "/privacy",
                "termsOfServiceURL": openai["server"] + "/terms",
                "defaultPrompt": openai["defaultPrompt"],
                "logo": "./assets/logo.png",
                "composerIcon": "./assets/logo.png",
            },
            "onboardingSkill": "./skills/onboarding/SKILL.md",
            # The portal needs a recording, but an upload is accepted without one.
            "review": {k: v for k, v in openai["review"].items() if v != ""},
            "publication": {"release_notes": openai["releaseNotes"]},
        }},
    })
    out[OPENAI / "mcp.json"] = dump({
        "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
        "mcpServers": {"cog-notes": {
            "type": "streamable-http",
            "url": openai["server"] + "/mcp",
            "extensions": {"com.openai": {"auth": {"type": "none"}}},
        }},
    })
    out[ROOT / ".agents" / "plugins" / "marketplace.json"] = dump({
        "name": NAME,
        "interface": {"displayName": info["displayName"]},
        "plugins": [{
            "name": NAME,
            "source": {"source": "local", "path": f"./{OPENAI.relative_to(ROOT).as_posix()}"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Productivity",
        }],
    })
    # The Gemini extension is the whole repository, so it carries the full skill pack.
    # Without contextFileName, Gemini CLI loads the root GEMINI.md, which holds vault rules, in every session.
    out[ROOT / "gemini-extension.json"] = dump({
        "name": NAME,
        "version": version,
        "description": info["geminiDescription"],
        "contextFileName": "packaging/native/gemini-context.md",
    })
    return out


def main():
    check = "--check" in sys.argv[1:]
    errors = []
    files = outputs()
    lint(errors, files)
    # The listed folders hold only known files, and never a symlink.
    sources = {SRC / "README.md", *skill_files()}
    for path in SRC.rglob("*"):
        if path.is_symlink() or (path.is_file() and path not in files and path not in sources):
            errors.append(f"{path.relative_to(ROOT)}: unexpected file in the Claude plugin")
    stale = [p for p, data in files.items() if not p.is_file() or p.read_bytes() != data]
    extra = [p for p in OPENAI.rglob("*") if p.is_symlink() or (p.is_file() and p not in files)] if OPENAI.is_dir() else []
    if check:
        errors += [f"{p.relative_to(ROOT)}: out of date, run packaging/native/build.py" for p in stale]
        errors += [f"{p.relative_to(ROOT)}: not produced by the build" for p in extra]
    if errors:
        sys.exit("\n".join(errors))
    if check:
        print(f"Native plugins are in sync ({len(files)} generated files)")
        return
    for path in extra:
        path.unlink()
    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[path])
    ZIP.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in files if OPENAI in p.parents):
            # Fixed timestamp, so the same content always gives the same ZIP.
            entry = zipfile.ZipInfo(f"{NAME}/{path.relative_to(OPENAI).as_posix()}", (2026, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, files[path])
    print(f"Built {len(files)} files and {ZIP.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
