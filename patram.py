"""Load Patram 1.5 7B and ask it about one page. Needs about 20 GB of GPU memory (Kaggle "GPU T4 x2" works)."""
import os, time
import torch

MODEL_ID = "bharatgenai/Patram1.5-7B"
processor = model = None

def load(token):
    global processor, model
    if model is not None: print("Patram is already loaded."); return          # so the last step of the notebook can run again after a new link
    from transformers import AutoModelForImageTextToText, AutoProcessor
    os.environ["HF_TOKEN"] = token  # needed: without this, Patram's image reader is silently skipped
    start = time.time()
    processor = AutoProcessor.from_pretrained(MODEL_ID, trust_remote_code=True, token=token)
    assert hasattr(processor, "tokenizer"), "Only the text part of Patram loaded. Check the token, then load again."
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, trust_remote_code=True, token=token,
        torch_dtype=torch.float16,  # T4 has no fast bf16
        device_map="auto",          # splits the full model across both T4s
    ).eval()
    places = {str(p) for p in model.hf_device_map.values()}
    print("Patram loaded in %.1f minutes, on: %s" % ((time.time() - start) / 60, sorted(places)))
    if places & {"cpu", "disk"}: print("PROBLEM: part of Patram is not on the GPU, so it will be very slow. Restart the session and run once.")

def _ask(image, prompt, max_new_tokens):
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
    text = processor.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = processor(text=text, images=[image.convert("RGB")], return_tensors="pt").to(model.device)
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)   # no sampling: same page, same answer
    return processor.post_process_image_text_to_text(out[:, inputs["input_ids"].shape[1]:])[0].strip()

def ask(image, prompt, max_new_tokens=1024):
    """If the GPU runs out of memory, try once more with a smaller picture."""
    try: return _ask(image, prompt, max_new_tokens)
    except torch.cuda.OutOfMemoryError: pass
    torch.cuda.empty_cache(); w, h = image.size
    return _ask(image.resize((int(w * 0.8), int(h * 0.8)), 3), prompt, max_new_tokens)
