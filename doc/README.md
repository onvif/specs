# ONVIF Technical Specifications
This folder contains the sources of the ONVIF Technical Specifications.

## Cross-document references

To reference a section, annex, table or figure of another specification in this folder, use a
DocBook `olink` instead of a hard-coded number, so the number stays correct when the target
document is restructured:

```xml
<para>... as described in section
  <olink targetdoc="Streaming" targetptr="rtsp-non-aggregate-control"/>
  of the ONVIF Streaming Specification.</para>
```

- `targetdoc` is the file name of the target document without `.xml` (e.g. `Core`, `Streaming`, `Media2`).
- `targetptr` is the `xml:id` of the target element. Add one to the target element if it is
  missing, preferably a readable and stable one:
  `<section xml:id="rtsp-non-aggregate-control">`.
- The olink is replaced by the number only (e.g. `5.2.1.1`, `Annex A`, `Table 3`) as plain
  text, so write the surrounding text ("section", "of the ONVIF ... Specification") yourself.

`build/build.pl` first collects the numbering of all referenced documents into `out/olink/`
and then generates the PDFs. An olink that cannot be resolved is rendered as `??` and makes the
build fail.

## Document preview

For a preview of the merged documents visit:  
  https://developer.onvif.org/pub/specs/branches/development/doc/index.html

For a preview of branches select the branch via:  
https://developer.onvif.org/pub/specs

Note on branches and forks: the above links do not automatically update.

For security reasons browsers do not execute stylesheets when accessing local html files.
Use a web server for serving your specs checkout in order to view both wsdl and DocBook files.

One compact option is to use [Python 3](https://www.python.org/downloads/) with
the following script

```
#!/usr/bin/env python3

import http.server
import socketserver
import threading
import webbrowser
import time

HOST = "localhost"
PORT = 80


class HttpRequestHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        "": "application/octet-stream",
        ".css": "text/css",
        ".html": "text/html",
        ".jpg": "image/jpg",
        ".js": "application/x-javascript",
        ".json": "application/json",
        ".manifest": "text/cache-manifest",
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".svg": "image/svg+xml",
        ".wasm": "application/wasm",
        ".xml": "application/xml",
        ".xslt": "application/xml",
        ".wsdl": "text/xml",
    }

def spawn_browser():
    time.sleep (1)
    webbrowser.open(f"http://{HOST}:{PORT}")

try:
    with socketserver.TCPServer((HOST, PORT), HttpRequestHandler) as httpd:
        print(f"serving at http://{HOST}:{PORT}")
        print(f"to stop, close the browser and press CTRL+C")
        threading.Thread(target=spawn_browser).start()
        httpd.serve_forever()
except KeyboardInterrupt:
    pass
```
