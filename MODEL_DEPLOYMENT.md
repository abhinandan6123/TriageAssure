# Real-model execution and deployment notes

## Models declared by the experiment configuration

`configs/experiment8.json` declares:
- L1: `Qwen/Qwen3-8B`
- L2: `ibm-granite/granite-3.3-8b-instruct`

The configuration specifies greedy non-thinking decoding, 4-bit NF4 quantization on GPU and a 160-token generation limit. The experiment runners are the model execution path:

- `python experiments/run_experiment8.py`
- `python experiments/run_experiment17.py --llm`

Use the exact configuration and model revisions recorded for the study when reproducing results. Do not silently substitute a different checkpoint or decoding configuration.

## Dependencies and hardware

Install the core requirements and the additional packages in `requirements-llm.txt` in a compatible CUDA environment. `bitsandbytes` and 4-bit NF4 inference require compatible GPU/CUDA/PyTorch combinations. Verify the selected model's current license, access policy, memory needs and runtime compatibility before provisioning.

## Important deployment distinction

The Render service defined by `render.yaml` serves the FastAPI research dashboard and static assets. It does not load Qwen3-8B or Granite 3.3 8B, and it does not expose a model inference endpoint. The free CPU web tier is not suitable for hosting these 8B models.

A hosted inference deployment requires a separate GPU-capable provider/endpoint, exact model revisions, secrets, resource sizing, request authentication, rate limits and monitoring. No provider credentials or GPU environment were included with the repository upload, so a hosted model endpoint could not be truthfully created or tested in this packaging pass.

The project is therefore packaged with its real-model experiment code, configuration, declared model identifiers and owner-submitted experiment evidence. The live dashboard remains a read-only research console. Do not describe it as live LLM inference.
