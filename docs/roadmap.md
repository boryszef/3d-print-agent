# print-agent roadmap

## Summary
Models are version-controlled build123d Python files that live in separate model repos. The user
asks Claude Code for a model. Claude uses 3D-printing context, supplied by a skill, to write a draft
file, then checks it through print-agent's MCP tools: a build, a geometry report and rendered views.
The user edits the file by hand, and the loop repeats, just like with ordinary code. The finished
STL goes into a slicer, where all printer and filament settings live. This document lists what's
missing and the order of the slices that close those gaps.

## Target workflow
1. The user asks for a model in a model repo.
2. Claude writes or edits `<model>.py`, following the conventions and the 3D-printing skill.
3. Claude builds it and checks it with the MCP tools (report, renders, design checks), then fixes and repeats.
4. The user reviews the file, edits it by hand and rebuilds with `print-agent build`.
5. The user commits the model file and loads the STL into the slicer.

## Design principle: parametric, minimal parameters
Every model is parametric, with as few independent parameters as possible. Every other dimension
is derived from them in code, following the design intent. Example: "a cube with a hole half the
edge" has one parameter, `EDGE`, and `HOLE_DIAMETER = EDGE / 2`. Changing `EDGE` rescales the whole
part consistently. A value becomes a separate parameter only when the user asks for it to vary
independently, or when it's a fixed physical constraint, such as a bolt size or a fit tolerance.
This applies to the model file convention, the 3D-printing skill and, later, parameter overrides.

## What's missing

### 1. Workflow foundation
| Gap | Why |
|---|---|
| **Build from a file**: `build_model(path)` reads a `.py` model file; outputs go next to it or into a git-ignored `build/` | Inline code is invisible to the user and to git. The file must be the shared source of truth |
| **CLI `print-agent build FILE`** | The user can rebuild after a manual edit, without Claude |
| **Model file conventions** *(done)*: parameters as constants at the top, `result` at the end, a docstring with intent, and the minimal-parameter rule | Readable, tweakable files for both sides |
| **Use from other repos**: a Claude Code plugin bundling the MCP server and the skill, or `claude mcp add --scope user` | Model repos are separate |

### 2. Context for the agent
| Gap | Why |
|---|---|
| **3D-printing skill** (`SKILL.md`): parametric modelling with minimal independent parameters (see the design principle above), mm units, Z up, part sitting on z=0 with a flat base, hole and fit tolerances (+0.2–0.4 mm), min wall ≈ 1.2 mm, 45° overhangs, bridging, print orientation, build123d idioms (algebra mode, `Align`, `fillet`) | So drafts are printable by default. A skill loads on demand and fits better than the short MCP `instructions` |

**Scope boundary:** printer, filament and slicing settings (bed size, nozzle, supports, infill)
belong in the slicer. print-agent only prepares the model: correct geometry, design that prints
well, an STL ready to import.

### 3. Verification tools (MCP)
| Gap | Why |
|---|---|
| **Geometry report** *(done)* in the build result: bbox, volume, solid count, `is_valid`, sitting on z=0 | A cheap first check that catches wrong scale or a broken boolean |
| **Rendered projections**: PNG views (iso, top, front, side) returned as MCP images | The agent can *see* the part. Options to compare: build123d `export_svg` (hidden-line) converted to PNG, or an offscreen mesh renderer |
| **Design checks**: steep overhang faces, walls thinner than ~1.2 mm, a flat base on z=0 | Catches design problems that no slicer setting fixes |
| **Section views** at a given plane | Inspect internal features such as holes and channels |

### 4. Output and the human loop
| Gap | Why |
|---|---|
| **STEP export** | CAD exchange (STL stays the slicer format) |
| **Live viewer for the user** (e.g. ocp_vscode, or `build --watch` with re-export) | Fast visual feedback while editing by hand |
| **Model tests**: pytest asserting dimensions and fits | "Just like regular code": edits that break a key dimension show up as failures |
| **Parameter overrides** (`build FILE -p width=20`) | Variants without editing the file |

## Proposed order (one slice at a time, each planned and tested)
1. ~~**Models as files + CLI**: `build_model(path)`, `print-agent build FILE`, output layout, file conventions.~~ *(done)*
2. ~~**Geometry report** in the build result.~~ *(done)*
3. **Rendered projections** (pick the renderer in that slice's plan). *(next)*
4. **3D-printing skill**: write it once there's enough tool surface to reference.
5. **Packaging as a Claude Code plugin** (MCP + skill), tried in a fresh model repo.
6. **Design checks**.
7. **STEP export**, **model tests** template, **viewer/watch**, **parameter overrides**: as needed.

Rationale: 1 makes the loop real. 2 and 3 give Claude eyes. 4 and 5 make it usable in real model
repos. The rest refines the results.
