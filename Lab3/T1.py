"""Module to parse and format markdown headers into ASCII style."""

# pylint: disable=invalid-name

from typing import List


def parse_markdown_headers(text: str) -> str:
    """Convert markdown headers to ASCII formatting.

    Rules:
    - # Header -> HEADER followed by ======
    - ## Header -> Header followed by -----
    - ### Header and above -> unchanged
    - Headers can appear anywhere in text.
    - Non-header text is preserved exactly.
    """
    result: List[str] = []
    i = 0
    text_length = len(text)

    while i < text_length:
        if text[i] == "#":
            hash_count = 0
            j = i

            while j < text_length and text[j] == "#":
                hash_count += 1
                j += 1

            if hash_count in (1, 2) and j < text_length and text[j] == " ":
                header_start = j + 1
                k = header_start

                while k < text_length and text[k] != "\n":
                    k += 1

                header_text: List[str] = []
                h = header_start
                while h < k:
                    header_text.append(text[h])
                    h += 1

                header_end = len(header_text)
                while (
                    header_end > 0
                    and header_text[header_end - 1] == " "
                ):
                    header_end -= 1

                clean_header = "".join(
                    header_text[x] for x in range(header_end)
                )

                if hash_count == 1:
                    result.append(clean_header.upper())
                    result.append("\n")
                    result.append("=" * len(clean_header))
                else:
                    result.append(clean_header)
                    result.append("\n")
                    result.append("-" * len(clean_header))

                if k < text_length:
                    result.append("\n")

                i = k + 1 if k < text_length else k
                continue

            count = 0
            while count < hash_count:
                result.append("#")
                count += 1

            i = j
            continue

        result.append(text[i])
        i += 1

    return "".join(result)


if __name__ == "__main__":
    test1 = "# Main Title\nContent here\n## Subsection"
    test2 = "Text before\n# Header in middle\nText after"
    test3 = "### This should remain unchanged"
    test4 = "#### Also unchanged\n# But this gets formatted"

    print(parse_markdown_headers(test1))
    print()
    print(parse_markdown_headers(test2))
    print()
    print(parse_markdown_headers(test3))
    print()
    print(parse_markdown_headers(test4))
