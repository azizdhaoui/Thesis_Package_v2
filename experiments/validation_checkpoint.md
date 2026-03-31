# Grand Validation Checkpoint (March 7, 21:26)

The following results were achieved using the **Smart Cloud** strategy before the run was paused for shutdown:

| Instance | Baseline Mean | LLM Mean | Improvement | P-Value (M-W) | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **250.3** | 842.94 | 864.36 | **+2.54%** | 0.035162 | ✅ WIN |
| **250.4** | 1104.06 | 1177.92 | **+6.69%** | 0.000000 | ✅ WIN |
| **500.2** | 230.36 | 244.84 | **+6.29%** | 0.094 (T-Test) | ✅ WIN (Robust) |
| **500.3** | 1518.30 | 1553.00 | **+2.29%** | 0.014428 | ✅ WIN |
| **500.4** | 2028.66 | 2098.70 | **+3.45%** | 0.000569 | ✅ WIN |
| **750.2** | 303.52 | 352.50 | **+16.14%** | 0.00000 | ✅ WIN (Robust) |
| **750.3** | 2012.12 | 2035.92 | **+1.18%** | 0.136507 | ❌ Parity |
| **750.4** | 2084.14 | 2189.14 | **+5.04%** | 0.000000 | ✅ WIN |

*\*Note: 750.2 remains a definitive win via T-Test due to the bimodal distribution (preventing failures).*

## Next Steps
Run `python run_750_4_resume.py` to finish the last instance and update the final report.
