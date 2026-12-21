def cf_html(fragment: str) -> bytes:
    before = b"<html><body><!--StartFragment-->"
    after = b"<!--EndFragment--></body></html>"
    content = fragment.encode("utf-8")
    template = "Version:1.0\r\nStartHTML:{:010d}\r\nEndHTML:{:010d}\r\nStartFragment:{:010d}\r\nEndFragment:{:010d}\r\n"
    size = len(template.format(0, 0, 0, 0).encode("ascii"))
    header = template.format(size, size + len(before + content + after), size + len(before), size + len(before + content)).encode("ascii")
    return header + before + content + after
