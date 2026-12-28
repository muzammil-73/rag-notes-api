# Sample Document: A Short Guide to HTTP Caching

This is a short sample document included so the project has something to search. It was written for this repository as demo content.

## What a cache does

A cache keeps a copy of a response so the same request can be answered again without doing all the work twice. On the web, caches live in several places: inside the browser, in a shared proxy run by a company or ISP, and in a content delivery network (CDN) that sits in front of the origin server. Each copy that is reused saves a round trip, lowers load on the origin, and makes pages feel faster for the user.

## Fresh and stale responses

Every cached response is either fresh or stale. A fresh response can be reused straight away. A stale response has passed its lifetime and has to be checked with the server before it is used again.

The server sets the lifetime with the `Cache-Control` header. The directive `max-age=600` means the response stays fresh for 600 seconds after it was generated. The older `Expires` header gives an absolute date instead, but when both are present, `max-age` wins.

## Directives that change the rules

- `no-store` tells every cache not to keep a copy at all. Use it for responses that contain sensitive data, such as bank balances.
- `no-cache` does not mean "do not cache". It means a cache may keep the copy but must revalidate it with the server before every reuse.
- `private` allows only the browser to store the response, while shared caches such as proxies and CDNs must not.
- `public` allows shared caches to store the response, even for requests that carried credentials.
- `immutable` promises that the content will never change during its lifetime, so the browser can skip revalidation even when the user reloads the page.

## Revalidation with validators

When a stale response needs checking, the cache sends a conditional request instead of downloading the whole thing again. This works through validators.

An `ETag` is an opaque identifier for one version of a resource, often a hash of its content. The cache sends it back in an `If-None-Match` header. The `Last-Modified` header works the same way with a timestamp, sent back in `If-Modified-Since`.

If the resource has not changed, the server replies with `304 Not Modified` and an empty body, and the cache marks its stored copy as fresh again. If it has changed, the server sends a normal `200 OK` with the new content.

## Cache keys and the Vary header

A cache finds stored responses by a cache key, which is usually the request method plus the full URL. Some responses differ by request headers, for example a page served in different languages. The `Vary` header lists those request headers, such as `Vary: Accept-Language`, so the cache stores a separate copy for each value. Varying on a header with many possible values, like `User-Agent`, splits the cache into many small pieces and lowers the hit ratio.

## Cache busting

Long lifetimes are fast but make updates hard: users keep the old file until it expires. The common fix is cache busting. Static files such as scripts and stylesheets get a content hash in their file name, for example `app.3f9a1c.js`, and are served with a long `max-age` and `immutable`. When the file changes, its name changes, so browsers fetch the new version right away. The HTML page that links to these files is given a short lifetime or `no-cache`, so it always points to the latest names.

## Measuring a cache

The main number to watch is the cache hit ratio: the share of requests answered from the cache rather than the origin. A higher hit ratio means less traffic to the origin server and lower latency for users. Many CDNs report it per URL, which helps find responses that are missing caching headers.
