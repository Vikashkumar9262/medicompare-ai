"""Optional locally fine-tuned token classifier. Outputs must be manually verified."""
def extract(text,model_path):
    from transformers import AutoTokenizer,AutoModelForTokenClassification,pipeline
    tokenizer=AutoTokenizer.from_pretrained(model_path,local_files_only=True); model=AutoModelForTokenClassification.from_pretrained(model_path,local_files_only=True); return pipeline('token-classification',model=model,tokenizer=tokenizer,aggregation_strategy='simple')(text)
