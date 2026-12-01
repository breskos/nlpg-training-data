# NLPG Training Data: German Question Classification

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
![Language: German](https://img.shields.io/badge/language-German-blue.svg)
![Questions: 5,586](https://img.shields.io/badge/questions-5%2C586-green.svg)

German-language datasets for classifying questions, the first step of many
question answering, search and assistant systems. Two tasks:

| Task | What the label says | Labels | Questions |
|---|---|---|---:|
| **Answer Type** | *what kind of thing* the answer is (a city, a date, a person …) | 6 coarse / 50 fine | 4,679 |
| **Answer Representation** | *how* the answer should be presented | 3 | 907 |

All questions are written in natural German, from everyday topics to
history, science, politics, sports and pop culture across Germany, Austria and
Switzerland.

## Quick start

```python
import json

def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]

train = load("data/answer_type/train.jsonl")
print(train[0])
# {'id': 'answer_type-train-00001', 'question': 'Was ist die Abkürzung von "Und so weiter"?',
#  'coarse': 'ABBREVIATION', 'fine': 'ABB_ABBREVIATION', 'source': '2015'}
```

With 🤗 Datasets:

```python
from datasets import load_dataset

ds = load_dataset("json", data_files={
    "train": "data/answer_type/train.jsonl",
    "test": "data/answer_type/test.jsonl",
})
```

With pandas:

```python
import pandas as pd

df = pd.read_json("data/answer_representation/train.jsonl", lines=True)
```

## Tasks

### Answer Type

Each question gets a **coarse** and a **fine** label from the established
two-level question taxonomy (6 coarse classes, 50 fine classes). The fine label
is the first three letters of the coarse class, an underscore and the
subclass name (for example `LOC_CITY`).

| Coarse | Fine labels |
|---|---|
| `ABBREVIATION` | `ABB_ABBREVIATION` (the short form is asked for), `ABB_EXPRESSION` (the long form is asked for) |
| `DESCRIPTION` | `DES_DEFINITION`, `DES_DESCRIPTION`, `DES_MANNER` (how?), `DES_REASON` (why?) |
| `ENTITY` | `ENT_ANIMAL`, `ENT_BODY`, `ENT_COLOR`, `ENT_CREATIVE`, `ENT_CURRENCY`, `ENT_EVENT`, `ENT_FOOD`, `ENT_INSTRUMENT`, `ENT_LANG`, `ENT_LETTER`, `ENT_MEDICINE`, `ENT_OTHER`, `ENT_PLANT`, `ENT_PRODUCT`, `ENT_RELIGION`, `ENT_SPORT`, `ENT_SUBSTANCE`, `ENT_SYMBOL`, `ENT_TECHNIQUE`, `ENT_TERM`, `ENT_VEHICLE`, `ENT_WORD` |
| `HUMAN` | `HUM_DESCRIPTION` (who is …?), `HUM_GROUP`, `HUM_INDIVIDUAL`, `HUM_TITLE` |
| `LOCATION` | `LOC_CITY`, `LOC_COUNTRY`, `LOC_MOUNTAIN`, `LOC_OTHER`, `LOC_STATE` |
| `NUMERIC` | `NUM_CODE`, `NUM_COUNT`, `NUM_DATE`, `NUM_DISTANCE`, `NUM_MONEY`, `NUM_ORDER`, `NUM_OTHER`, `NUM_PERCENT`, `NUM_PERIOD`, `NUM_SPEED`, `NUM_TEMP`, `NUM_VOLSIZE`, `NUM_WEIGHT` |

Examples:

| Question | Coarse | Fine |
|---|---|---|
| Was ist die Hauptstadt von Australien? | `LOCATION` | `LOC_CITY` |
| Wofür steht die Abkürzung DSGVO? | `ABBREVIATION` | `ABB_EXPRESSION` |
| Warum ist der Himmel blau? | `DESCRIPTION` | `DES_REASON` |
| Wer hat das Telefon erfunden? | `HUMAN` | `HUM_INDIVIDUAL` |
| Wie schnell ist ein Gepard? | `NUMERIC` | `NUM_SPEED` |

### Answer Representation

Tells a system whether the answer should be a single value, a list or a
paragraph of text.

| Label | Meaning | Example |
|---|---|---|
| `FACT` | one short answer: a name, a number, a date | Wann wurde Wikipedia gegründet? |
| `LIST` | several items | Welche Länder grenzen an Deutschland? |
| `PARAGRAPH` | an explanation or description | Wie funktioniert eine Wärmepumpe? |

## Data format

The ready-to-use splits are UTF-8 [JSON Lines](https://jsonlines.org/) files,
one question per line:

```
data/
├── answer_type/
│   ├── train.jsonl
│   └── test.jsonl
└── answer_representation/
    ├── train.jsonl
    └── test.jsonl
```

| Field | Task | Description |
|---|---|---|
| `id` | both | stable identifier, e.g. `answer_type-test-00042` |
| `question` | both | the German question |
| `coarse` | answer type | coarse label |
| `fine` | answer type | fine label |
| `label` | answer representation | `FACT`, `LIST` or `PARAGRAPH` |
| `source` | both | `2015` (original release) or `2026` (extension) |

## Statistics

### Answer Type

| Coarse | train | test | total |
|---|---:|---:|---:|
| ABBREVIATION | 168 | 53 | 221 |
| DESCRIPTION | 335 | 121 | 456 |
| ENTITY | 1,449 | 519 | 1,968 |
| HUMAN | 276 | 97 | 373 |
| LOCATION | 341 | 125 | 466 |
| NUMERIC | 878 | 317 | 1,195 |
| **Total** | **3,447** | **1,232** | **4,679** |

Every fine label has between 70 and 115 questions. Run
`python3 scripts/build.py` to print the full per-label table.

### Answer Representation

| Label | train | test | total |
|---|---:|---:|---:|
| FACT | 244 | 68 | 312 |
| LIST | 237 | 64 | 301 |
| PARAGRAPH | 239 | 55 | 294 |
| **Total** | **720** | **187** | **907** |

## How the dataset is built

The files in `data/` are generated from plain-text sources in `raw/` and
should not be edited by hand:

```
raw/
├── 2015/                       # original release, kept verbatim
│   ├── answer_type/{train,test}/<coarse>.txt     # "question#FINE_LABEL"
│   └── answer_representation/questions.txt       # "question#LABEL"
└── 2026/                       # extension
    ├── answer_type/<coarse>.txt                  # "# LABEL" header, then one question per line
    └── answer_representation/questions.txt
```

```bash
python3 scripts/build.py          # regenerate data/ and print statistics
python3 scripts/build.py --check  # exit non-zero if data/ is out of date
```

The build script needs only the Python standard library. It:

- normalizes Unicode and whitespace and leaves spelling unchanged;
- removes duplicates, comparing case-insensitively and ignoring quotes and
  final punctuation;
- keeps the original 2015 test split, so a question that appears in both
  splits stays in **test** only and the splits do not overlap;
- assigns new questions to train or test from a hash of the question text
  (about 80/20). The split is the same on every run and does not change
  when questions are added elsewhere;
- checks every label against the taxonomy.

### Adding questions

1. Add lines under the matching `# LABEL` header in `raw/2026/…`, or start a
   new file there.
2. Run `python3 scripts/build.py` and check the reported duplicates.
3. Commit `raw/` and `data/` together.

## Provenance and limitations

- **2015** questions were written and labeled by hand. They are kept as
  released, including occasional typos and a small amount of label noise.
  The original answer-representation file gave five questions two different
  labels. The build script resolves them with an explicit override list.
- **2026** questions were written with the help of a large language model and
  checked for duplicates, wording and labels. Use the `source` field to
  evaluate on one origin only.
- The questions are labeled for their *type*. Facts mentioned in them (dates,
  prices, rankings) were not checked and may be outdated. Do not use the
  dataset as a source of facts.
- Some fine classes overlap by nature, for example `ENT_TERM` and `ENT_WORD`,
  or `NUM_OTHER` and the more specific numeric classes. Expect fine-label
  accuracy to be lower than coarse-label accuracy.

## Changelog

**2026**
- Over two times more data: answer type 2,259 → 4,679 questions, answer
  representation 502 → 907 questions.
- All 50 fine classes are in the test split. `ENT_OTHER` and `NUM_OTHER`
  were missing before.
- Removed the overlap between train and test: the 2015 release had two
  test files copied into `train_data/`.
- Removed duplicates and resolved conflicting labels.
- Uniform JSONL format and a reproducible build script.
- License changed from BSD-3-Clause to CC BY 4.0.

**2017**
- First public release of the 2015 data.

## Citation

```bibtex
@misc{bresk_nlpg_training_data,
  author       = {Bresk, Alexander},
  title        = {{NLPG} Training Data: German Question Classification},
  year         = {2026},
  howpublished = {\url{https://github.com/breskos/nlpg-training-data}}
}
```

## License

The dataset is licensed under the
[Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
You may share and adapt it for any purpose, including commercial use, as long
as you give appropriate credit. See [LICENSE](LICENSE).
