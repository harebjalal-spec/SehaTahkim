import os
import json
import logging
import pickle
import numpy as np
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)

INDEX_DIR = Path(settings.BASE_DIR) / 'var' / 'indices'
INDEX_PATH = INDEX_DIR / 'legal.faiss'
META_PATH = INDEX_DIR / 'legal_meta.json'
VECTORIZER_PATH = INDEX_DIR / 'tfidf_vectorizer.pkl'

try:
    import faiss
except ImportError:
    faiss = None
    logger.warning("faiss-cpu not available. FAISS indexing will be disabled.")


class LegalIndexBuilder:

    def build_index(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from legal_library.models import LegalChunk, LawArticle

        if faiss is None:
            logger.error("Cannot build index: faiss is not installed")
            return

        INDEX_DIR.mkdir(parents=True, exist_ok=True)

        texts = []
        metadata = []

        chunks = LegalChunk.objects.select_related(
            'document_version__document'
        ).all()
        for chunk in chunks:
            text_blob = f"{chunk.content} {chunk.content_ar}".strip()
            if not text_blob:
                continue
            texts.append(text_blob)
            doc = chunk.document_version.document
            metadata.append({
                "id": chunk.pk,
                "type": "chunk",
                "chunk_id": chunk.chunk_id,
                "title": doc.title or doc.title_ar,
                "source": doc.category,
                "language": "bilingual",
            })

        articles = LawArticle.objects.select_related('law').all()
        for article in articles:
            text_blob = f"{article.text_en} {article.text_ar}".strip()
            if not text_blob:
                continue
            texts.append(text_blob)
            metadata.append({
                "id": article.pk,
                "type": "article",
                "chunk_id": article.article_number,
                "title": article.law.title_en or article.law.title_ar,
                "source": article.law.category,
                "language": "bilingual",
            })

        if not texts:
            logger.warning("No texts found to index")
            return

        vectorizer = TfidfVectorizer(
            max_features=10000,
            sublinear_tf=True,
            analyzer='word',
            token_pattern=r'(?u)\b\w+\b',
        )
        tfidf_matrix = vectorizer.fit_transform(texts)
        vectors = np.asarray(tfidf_matrix.todense(), dtype=np.float32)

        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1
        vectors = vectors / norms

        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors)

        faiss.write_index(index, str(INDEX_PATH))

        with open(META_PATH, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        with open(VECTORIZER_PATH, 'wb') as f:
            pickle.dump(vectorizer, f)

        chunk_count = sum(1 for m in metadata if m['type'] == 'chunk')
        article_count = sum(1 for m in metadata if m['type'] == 'article')
        logger.info(
            f"Built FAISS index: {chunk_count} chunks, "
            f"{article_count} articles, {len(metadata)} total vectors"
        )

    def get_index_stats(self):
        stats = {
            "indexed_items": 0,
            "index_file_size": 0,
            "meta_file_size": 0,
            "vectorizer_file_size": 0,
        }

        if META_PATH.exists():
            with open(META_PATH, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            stats["indexed_items"] = len(metadata)
            stats["meta_file_size"] = META_PATH.stat().st_size

        if INDEX_PATH.exists():
            stats["index_file_size"] = INDEX_PATH.stat().st_size

        if VECTORIZER_PATH.exists():
            stats["vectorizer_file_size"] = VECTORIZER_PATH.stat().st_size

        return stats


class LegalRetriever:
    _index = None
    _metadata = None
    _vectorizer = None

    def __init__(self):
        self._load_index()

    def _load_index(self):
        if LegalRetriever._index is not None:
            return

        if not INDEX_PATH.exists():
            logger.warning("FAISS index not found at %s. Run build_legal_index first.", INDEX_PATH)
            return

        if faiss is None:
            logger.error("faiss is not installed, cannot load index")
            return

        try:
            LegalRetriever._index = faiss.read_index(str(INDEX_PATH))

            with open(META_PATH, 'r', encoding='utf-8') as f:
                LegalRetriever._metadata = json.load(f)

            with open(VECTORIZER_PATH, 'rb') as f:
                LegalRetriever._vectorizer = pickle.load(f)

            logger.info("Loaded FAISS index with %d vectors", LegalRetriever._index.ntotal)
        except Exception as e:
            logger.error("Failed to load FAISS index: %s", e)
            LegalRetriever._index = None
            LegalRetriever._metadata = None
            LegalRetriever._vectorizer = None

    def search(self, query_text, top_k=10):
        if LegalRetriever._index is None or LegalRetriever._vectorizer is None:
            logger.warning("Index not loaded, returning empty results")
            return []

        from legal_library.models import LegalChunk, LawArticle

        query_vec = LegalRetriever._vectorizer.transform([query_text])
        query_array = np.asarray(query_vec.todense(), dtype=np.float32)

        norm = np.linalg.norm(query_array)
        if norm > 0:
            query_array = query_array / norm

        scores, indices = LegalRetriever._index.search(query_array, top_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < 0 or idx >= len(LegalRetriever._metadata):
                continue

            meta = LegalRetriever._metadata[idx]
            score = float(scores[0][i])

            content_preview = ""
            try:
                if meta["type"] == "chunk":
                    obj = LegalChunk.objects.get(pk=meta["id"])
                    content_preview = (obj.content or obj.content_ar)[:300]
                elif meta["type"] == "article":
                    obj = LawArticle.objects.get(pk=meta["id"])
                    content_preview = (obj.text_en or obj.text_ar)[:300]
            except (LegalChunk.DoesNotExist, LawArticle.DoesNotExist):
                content_preview = ""

            results.append({
                "ref_id": meta["id"],
                "chunk_id": meta["chunk_id"],
                "title": meta["title"],
                "source": meta["source"],
                "score": score,
                "type": meta["type"],
                "content_preview": content_preview,
            })

        return results

    def format_citations(self, results):
        return [
            {
                "ref_id": r["ref_id"],
                "chunk_id": r["chunk_id"],
                "title": r["title"],
                "source": r["source"],
            }
            for r in results
        ]
