# Reusable continuation prompt

Copy the text in the block into a new conversation. Use it for normal development; for a restricted session, replace the last paragraph with the requested mode and stop condition as described in the [handoff protocol](../HANDOFF_PROTOCOL.md). Do not hard-code a milestone or an old branch here.

```text
Continue development of Neuromorphic Accelerator v1 in Xtimetraveler-Prime/Thesis.

Use the connected GitHub repository tools (or the actual repository checkout if available). Determine the active branch and PR from the current handoff and verify their actual state; do not default to main or an older handoff branch. Read these files at the active revision under Neuromorphic_Accelerator/v1/:
- AGENTS.md
- roadmap.md
- history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md (Current handoff section)
- docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md

Inspect the actual relevant source, tests, CI and referenced technical records. Follow the current roadmap and handoff, preserve the frozen digital twin and accepted evidence, respect the current physical workflow, and do not repeat accepted tests or builds merely to resume. Keep permanent rules, technical decisions/results, and development history in their designated locations. If preparing another handoff, follow development/HANDOFF_PROTOCOL.md and development/templates/HANDOFF_TEMPLATE.md.

Continue the next authorized development objective in a coherent implementation and verification increment on the existing active branch/PR. Report actual results and limitations, commit the relevant changes, provide exact local VS Code verification commands, and update the current handoff when the checkpoint materially changes. Do not merge without explicit direction. If a required result, source or tool is unavailable, identify the blocker rather than inventing a pass or repeating a consumed physical run.
```

Ordinary ChatGPT sessions may not automatically discover repository agent instructions. The explicit file references above are intentional. The current handoff and live Git state, not this stable prompt, supply the changing checkpoint.
