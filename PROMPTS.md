# Prompts Log

## Assignment 1

No AI-generated code was added to the Assignment 1 source files. AI assistance (Antigravity / Gemini) was used only to review the code, screenshots, and report against the assignment requirements and to help organize disclosure consistency:

1. "Check my assignment code (`sha256.py`, `merkle.py`, `blockchain.py`, `main.py`, `test_blockchain.py`, `README.md`) against the assignment requirements."
   - Received: verification of SHA-256, Merkle tree, PoW, and chain verification logic, plus recommendations to add `Machine-generated files: none.` to `README.md`, add `PROMPTS.md` and `report/draft.md`, and handle minor edge cases. (Suggested code patches were not applied; only my own code is in the repository.)

2. "Check my report PDF and two-client screenshots (`Miner1` and `Miner2`)."
   - Received: feedback that the initial screenshots showed only 2 mined blocks instead of at least 3, and instructions for capturing a clean 4-block (`Block #0`–`Block #3`) run, `Merkle proof`, and tampered `chain.json` check.

3. "Delete the old `chain.json`, list the steps to run `Miner1` and `Miner2`, check the GitHub repository, and update `PROMPTS.md`, `README.md`, and the report so AI help is disclosed consistently."
   - Received: removal of old `chain.json`, step-by-step console inputs for the demo, Moodle submission checklist, and consistent disclosure updates across `PROMPTS.md`, `README.md`, and the report.

## Assignment 2

In Assignment 2, core modules (`rsa.py`, `signature.py`, `wallet.py`, `transactions.py`, `pos_blockchain.py`, `experiments.py`, base `main_pos.py`, base `test_assignment2.py`, and initial `report/draft-2.md`) were written and committed under the student's Git identity, importing `sha256.py` and `merkle.py` from Assignment 1.

AI assistance (Antigravity / Gemini) was used within the limits permitted by Section 1.5 (Task 7 <= 70%, tests and helper scripts <= 70%, report layout after `report/draft-2.md` was committed) and committed separately under `Antigravity (Gemini) <ai@example.invalid>`:

1. "Explain what needs to be done and what is left in Assignment 2."
   - Received: comparison of `assignment-2` branch status, Assignment 2 code modules, unit tests, experiment, report requirements, and AI disclosure/marking rules.

2. "Do everything that is allowed in the assignment itself for AI, keeping my own code where required."
   - Received:
     - `main_pos.py` (Task 7, `view by assistant`, 56/383 code lines = 14.6%): added `va_next_validator_line`, `va_print_block_detail`, `va_show_blocks` (single-block inspection), and `va_verify_chain_screen` (verifying active chain or attack copy files), marked with `# assistant` and `View: virtual assistant`.
     - `attacks_generated.py` (`[AI]` helper module): generates 4 tampered copy JSON files (`attack_1_amount.json`, `attack_2_double_spend.json`, `attack_3_forged_sig.json`, `attack_4_wrong_validator.json`) and verifies each from disk.
     - `test_assignment2.py` (`TestAssignment2Extra_generated`, 94/273 code lines = 34.4%): added `# [AI]` tests for positive `unstake`, `choose_validator` zero-stake guard, all 4 attack file copies, and faucet/reward/supply checks.
     - `README.md`, `PROMPTS.md`, and `report/report-2.md`: added required module/tool disclosure, `h mod n` weakness explanation, updated prompt log, and structured report layout preserving the student's explanations from committed `report/draft-2.md` (with placeholders for student-chosen code snippets, screenshots, and final commit hash).
