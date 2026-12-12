"""Optional local SentenceTransformer model for experimental candidate retrieval."""
def rank(query,texts,model_path):
    from sentence_transformers import SentenceTransformer
    import numpy as np
    if not texts:return []
    model=SentenceTransformer(model_path,local_files_only=True);emb=model.encode([query,*texts],normalize_embeddings=True);scores=emb[1:]@emb[0];return [(int(i),float(scores[i])) for i in np.argsort(-scores)]
