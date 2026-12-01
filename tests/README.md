# Tests

# Test suite details
# OmniAI tests

Install the development test runner into the existing virtual environment, then run from the project root:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The default suite uses a deterministic fake text model and fake vector encoder, with a temporary real SQLite database and Chroma collection. It does not call LM Studio, download Sentence Transformers or load Whisper. LM Studio HTTP behavior and Whisper inference are mocked; PDF parsing and Chroma persistence run locally.

Run the opt-in cached Sentence Transformers integration test offline with:

```powershell
$env:OMNIAI_RUN_LOCAL_MODEL_TESTS = '1'
$env:HF_HUB_OFFLINE = '1'
python -m pytest -q -m local_model
Remove-Item Env:OMNIAI_RUN_LOCAL_MODEL_TESTS, Env:HF_HUB_OFFLINE
```
