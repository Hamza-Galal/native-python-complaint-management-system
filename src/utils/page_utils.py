from math import ceil


def paginate(items, page, size):
    """Return the standard paged response shape (items already sorted)."""
    total = len(items)
    start = page * size
    return {
        "content": items[start:start + size],
        "page": page,
        "size": size,
        "totalElements": total,
        "totalPages": ceil(total / size),
    }
