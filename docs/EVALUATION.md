# Retrieval checks

Run `python3 examples/benchmark.py` from the repository root. Each language includes 17 fictional pairs. Each pair combines a shared context with either a problematic statement or a control. The script checks whether the expected retrieval task locates a passage.

| Language | Problem statements | Controls |
|---|---:|---:|
| English | 17/17 | 17/17 |
| Chinese | 17/17 | 16/17 |

The fixtures informed vocabulary changes. A hit identifies a passage to inspect. Both correct and incorrect passages can match. These results do not measure semantic accuracy. No real thesis, network access or model invocation is required.
