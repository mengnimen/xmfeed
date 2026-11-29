#!/usr/bin/env python3
# Build RSS 2.0 feed for a Ximalaya album
import json, sys, time, urllib.request, urllib.parse, re, html

UA = "ting_v6.6.90_c5(Android 13)"
ALBUM = int(sys.argv[1]) if len(sys.argv) > 1 else 101474678

def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last = e
            time.sleep(1.2)
    raise last

def album_tracks(album):
    out, page = [], 1
    while True:
        u = ("https://mobile.ximalaya.com/mobile/v1/album/track?albumId=%d&device=android&pageId=%d&pageSize=30&version=6.6.90" % (album, page))
        d = get(u)
        if d.get("ret") != 0:
            raise RuntimeError("track list failed: %s" % d)
        lst = d["data"].get("list") or []
        out.extend(lst)
        if page >= (d["data"].get("maxPageId") or 1):
            break
        page += 1
    return out

def album_meta(album):
    u = "https://m.ximalaya.com/m-revision/page/album/queryAlbumPage/%d" % album
    d = get(u)
    ai = d["data"]["albumDetailInfo"]["albumInfo"]
    st = d["data"]["albumDetailInfo"]["statCountInfo"]
    return {
        "title": ai["title"],
        "intro": ai.get("shortIntro") or "",
        "cover": "https://imagev2.xmcdn.com/" + ai["cover"],
        "count": st.get("trackCount"),
    }

def srcs(ids):
    m = {}
    for i in range(0, len(ids), 20):
        chunk = ids[i:i+20]
        u = "https://www.ximalaya.com/revision/play/tracks?trackIds=" + ",".join(str(x) for x in chunk)
        d = get(u)
        for t in d.get("data", {}).get("tracksForAudioPlay") or []:
            m[t["trackId"]] = t.get("src")
    return m

def cdata(s):
    return "<![CDATA[" + str(s).replace("]]>", "]]]]><![CDATA[>") + "]]>"

def rfc822(ms):
    return time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime(ms / 1000))

def main():
    meta = album_meta(ALBUM)
    tracks = album_tracks(ALBUM)
    tracks.sort(key=lambda t: t.get("createdAt", 0), reverse=True)
    s = srcs([t["trackId"] for t in tracks])
    items = []
    for t in tracks:
        u = s.get(t["trackId"]) or ""
        u = u.replace("http://", "https://")
        desc = (t.get("intro") or "").strip()
        items.append("""    <item>
      <title>%s</title>
      <enclosure url="%s" type="audio/mp4" length="0"/>
      <guid isPermaLink="false">ximalaya-%s</guid>
      <pubDate>%s</pubDate>
      <itunes:duration>%d</itunes:duration>
      <description>%s</description>
      <link>https://www.ximalaya.com/sound/%s</link>
    </item>""" % (
            cdata(t["title"]), html.escape(u), t["trackId"], rfc822(t.get("createdAt") or 0),
            t.get("duration") or 0, cdata(desc), t["trackId"]))
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>%s</title>
    <link>https://www.ximalaya.com/album/%d</link>
    <atom:link href="" rel="self" type="application/rss+xml"/>
    <description>%s</description>
    <language>zh-cn</language>
    <itunes:author>罗永浩的十字路口</itunes:author>
    <itunes:image href="%s"/>
    <image><url>%s</url><title>%s</title><link>https://www.ximalaya.com/album/%d</link></image>
    <lastBuildDate>%s</lastBuildDate>
%s
  </channel>
</rss>
""" % (cdata(meta["title"]), ALBUM, cdata(meta["intro"]), html.escape(meta["cover"]),
       html.escape(meta["cover"]), cdata(meta["title"]), ALBUM,
       time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime()),
       "\n".join(items))
    open("/var/minis/workspace/xmfeed/feed.xml", "w", encoding="utf-8").write(xml)
    print("tracks:", len(tracks), "with src:", sum(1 for t in tracks if s.get(t["trackId"])), "bytes:", len(xml))
    print("newest:", tracks[0]["title"], rfc822(tracks[0]["createdAt"]))
    print("oldest:", tracks[-1]["title"], rfc822(tracks[-1]["createdAt"]))

main()
