# Multimodal PDF ingestion

The existing pipeline after loading remains unchanged:

`PDF -> LangChain Documents -> chunker -> Qwen3-Embedding-0.6B -> in-memory Qdrant -> existing retriever -> existing LLM`

`rag.multimodal_loader.load_multimodal_pdf` adds these elements before chunking:

- `text`: native text extracted with PyMuPDF.
- `ocr`: PP-StructureV3 text and layout blocks for scanned/low-text pages and usable embedded images.
- `table`: PP-StructureV3 table HTML/layout output.
- `image`: concise Qwen3-VL description of an important technical image or diagram.

Every document includes `document_id`, `page`, `source`, and `element_type`. OCR, table, and image documents include `image_path`.

## Install

`requirements.txt` contains the package list. PaddlePaddle wheels vary by operating system and CUDA version, so install the appropriate CPU or GPU PaddlePaddle wheel before running `pip install -r requirements.txt`.

The first OCR or VLM call downloads its model. Qwen3-VL should normally run on a GPU, so it is disabled by default. Until PyMuPDF is installed, the loader automatically falls back to the original `PyPDFLoader` text-only behavior.

## Environment configuration

Add optional settings to `.env`:

```dotenv
ENABLE_MULTIMODAL=true
ENABLE_PADDLE_OCR=true
ENABLE_TABLE_EXTRACTION=true
LAYOUT_ON_ALL_PAGES=false
PADDLE_DEVICE=cpu
PADDLE_OCR_LANG=en

# Qwen3-VL is optional and disabled by default.
ENABLE_VLM=false
VLM_MODEL=Qwen/Qwen3-VL-4B-Instruct
VLM_DEVICE_MAP=auto
VLM_MAX_IMAGES_PER_PDF=5
```

With `LAYOUT_ON_ALL_PAGES=false`, PP-StructureV3 runs only on pages with little native text. Set it to `true` to extract tables/layout from every page. Small images are skipped and Qwen3-VL is capped per PDF to avoid processing logos and decorative images.

The shared embedding model is `Qwen/Qwen3-Embedding-0.6B` (1024 dimensions). It embeds the chapter-wise chunks for in-memory Qdrant retrieval. You may configure `EMBEDDING_DEVICE=cpu` and `EMBEDDING_BATCH_SIZE=4` in `.env`; lower the batch size if memory is limited.

## Existing upload endpoint

`POST /upload` now calls the multimodal loader and then keeps the existing pipeline:

```python
pages = load_documents(pdf_path, document_id=document_id, source=filename)
chunks = chunk_documents(pages)
build_or_load_vectorstore(document_id, chunks)
```

Retrieval and answer generation need no changes.
