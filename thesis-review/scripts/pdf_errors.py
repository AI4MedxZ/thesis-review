"""Translate failures at PDF parser boundaries into actionable messages."""
from contextlib import contextmanager
from pathlib import Path
from environment import doctor


class PDFInputError(ValueError):
    pass


def no_text(path):
    return PDFInputError(f"{Path(path).name}: no readable text layer. Run OCR and verify the text. "
                         "未提取到正文，请先做 OCR 并核对识别结果。")


@contextmanager
def reading_pdf(path, *packages):
    name = Path(path).name
    doctor("pdf", only=packages or None)
    try:
        with Path(path).open("rb") as stream:
            if b"%PDF-" not in stream.read(1024):
                raise PDFInputError(f"{name}: invalid PDF. Export a new PDF. "
                                    "文件格式不符或已损坏，请重新导出 PDF。")
        yield
    except (PDFInputError, FileNotFoundError, PermissionError):
        raise
    except Exception as exc:
        # Backends wrap password errors differently. Do not expose parser
        # internals, document fragments or credentials in terminal output.
        reasons = []
        cause = exc
        for _ in range(6):
            if cause is None:
                break
            reasons.append(type(cause).__name__ + " " + str(cause))
            cause = cause.__cause__ or cause.__context__
        reason = " ".join(reasons).lower()
        if any(k in reason for k in ("password", "encrypted", "decrypt", "security handler")):
            raise PDFInputError(f"{name}: encrypted PDF. Provide an authorized readable copy. "
                                "PDF 已加密，请提供获准读取的未加密副本。") from None
        if isinstance(exc, OSError) and exc.errno is not None:
            raise
        raise PDFInputError(f"{name}: PDF parsing failed. Check the file or re-export it. "
                            "无法解析 PDF，请检查文件是否完整或重新导出。") from None
