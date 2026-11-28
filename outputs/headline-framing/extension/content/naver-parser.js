// 네이버 뉴스 화면에서 헤드라인과 사건 묶음을 읽는다.
// 네이버가 화면 구조를 바꾸면 이 파일의 SELECTORS만 고치면 된다.
// (2026-11-28 기준 news.naver.com/section/*, /cluster/* 에서 확인)

(function () {
  const SELECTORS = {
    item: "li.sa_item",                       // 기사 카드 하나
    titleLink: "a.sa_text_title",             // 기사 링크 (제목을 감쌈)
    title: ".sa_text_strong",                 // 제목 글자
    press: ".sa_text_press",                  // 언론사 이름
    datetime: ".sa_text_datetime",            // "3시간전" 같은 시간
    clusterLink: "a.sa_text_cluster",         // 같은 사건 묶음 링크 (/cluster/c_...)
    clusterNum: ".sa_text_cluster_num",       // 묶음 기사 수
    // 묶음 화면(/cluster/c_...) 전용
    clusterRoot: "[data-cluid]",
    clusterTitle: ".section_cluster_summary_text",
    clusterCount: ".section_cluster_summary_count",
  };

  // 파일럿과 같은 12곳 (README 기준). 이 밖의 언론사도 읽되 표시만 해 둔다.
  const PILOT_PRESS = new Set([
    "조선일보", "중앙일보", "동아일보", "한국일보", "경향신문", "한겨레",
    "매일경제", "한국경제", "KBS", "MBC", "SBS", "YTN",
  ]);

  const text = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");

  // https://n.news.naver.com/mnews/article/052/0002439349 → { oid: "052", aid: "0002439349" }
  function parseArticleUrl(href) {
    const m = /\/article\/(\d+)\/(\d+)/.exec(href || "");
    return m ? { oid: m[1], aid: m[2] } : null;
  }

  // /cluster/c_202611281030_00000044/section/100?... → "c_202611281030_00000044"
  function parseClusterId(href) {
    const m = /\/cluster\/(c_[0-9_]+)/.exec(href || "");
    return m ? m[1] : null;
  }

  function parseItem(li) {
    const link = li.querySelector(SELECTORS.titleLink);
    const title = text(li.querySelector(SELECTORS.title)) || text(link);
    if (!link || !title) return null;
    const ids = parseArticleUrl(link.href);
    const press = text(li.querySelector(SELECTORS.press));
    const clusterLink = li.querySelector(SELECTORS.clusterLink);
    return {
      id: ids ? `${ids.oid}_${ids.aid}` : link.href,
      title,
      press,
      pilotPress: PILOT_PRESS.has(press),
      url: link.href,
      time: text(li.querySelector(SELECTORS.datetime)),
      clusterId: clusterLink ? parseClusterId(clusterLink.getAttribute("href")) : null,
      clusterHref: clusterLink ? clusterLink.href : null,
      clusterSize: clusterLink ? Number(text(clusterLink.querySelector(SELECTORS.clusterNum))) || null : null,
      element: li,
    };
  }

  // 화면에 있는 모든 기사 카드. 같은 기사가 두 번 나오면 하나만 남긴다.
  function parseHeadlines(root = document) {
    const seen = new Set();
    const out = [];
    for (const li of root.querySelectorAll(SELECTORS.item)) {
      const h = parseItem(li);
      if (!h || seen.has(h.id)) continue;
      seen.add(h.id);
      out.push(h);
    }
    return out;
  }

  // 지금 보는 화면이 묶음 화면이면 묶음 정보, 아니면 null
  function parseClusterPage(doc = document) {
    const fromUrl = parseClusterId(doc.location ? doc.location.pathname : "");
    // fetch로 받은 문서(DOMParser)는 location이 없어서 data-cluid로 찾는다
    const root = doc.querySelector(SELECTORS.clusterRoot);
    const clusterId = fromUrl || (root && root.getAttribute("data-cluid"));
    if (!clusterId) return null;
    const countEl = doc.querySelector(SELECTORS.clusterCount);
    return {
      clusterId,
      title: text(doc.querySelector(SELECTORS.clusterTitle)),
      count: countEl ? parseInt(text(countEl), 10) || null : null,
    };
  }

  // 섹션 화면의 헤드라인을 사건 묶음별로 모은다 (묶음 없는 기사는 제외)
  function groupByCluster(headlines) {
    const groups = new Map();
    for (const h of headlines) {
      if (!h.clusterId) continue;
      if (!groups.has(h.clusterId)) groups.set(h.clusterId, []);
      groups.get(h.clusterId).push(h);
    }
    return groups;
  }

  window.HFNaver = { SELECTORS, PILOT_PRESS, parseItem, parseHeadlines, parseClusterPage, groupByCluster, parseClusterId, parseArticleUrl };
})();
