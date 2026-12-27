// ============================================================
//  影片連結（由 site_writeback.py 自動回寫，也可以手動改）
//  youtube ：影片 ID 或網址      short  ：直式重點版（Shorts）ID
//  duration：片長 "6:35"          sections：各小節開始秒數（數量＝小節數），null 用 content.js 預估
//  noVoice ：無旁白版 ID          mp4    ：自架 MP4（沒有 YouTube 時才用）
// ============================================================

window.SERIES_PLAYLIST = "https://www.youtube.com/playlist?list=PLUcTVBDuMBss"; // 系列播放清單網址（公開或不公開後才填）
window.SERIES_TRAILER = "";  // 系列前導片 ID（延續型系列）

window.VIDEO_LINKS = {
  u01: { youtube: "VUmJwO8uwPk", mp4: "", duration: "14:54", sections: [0, 65, 192, 322, 428, 531, 663, 782], noVoice: "", short: "" },
  u02: { youtube: "dBYJcPkpEUE", mp4: "", duration: "15:38", sections: [0, 78, 188, 304, 427, 533, 648, 779], noVoice: "", short: "" },
  u03: { youtube: "de8ZH1z_8Bk", mp4: "", duration: "14:44", sections: [0, 77, 188, 298, 400, 524, 635, 750], noVoice: "", short: "" },
  u04: { youtube: "ldjHffXuBKU", mp4: "", duration: "15:44", sections: [0, 96, 181, 304, 434, 526, 632, 787], noVoice: "", short: "" },
  u05: { youtube: "QTj1EV39RWg", mp4: "", duration: "15:44", sections: [0, 74, 186, 292, 435, 548, 683, 788], noVoice: "", short: "" },
  u06: { youtube: "JPsqfjmnCqc", mp4: "", duration: "15:43", sections: [0, 89, 193, 299, 400, 537, 686, 791], noVoice: "", short: "" },
  u07: { youtube: "vwqimreVp5k", mp4: "", duration: "15:45", sections: [0, 80, 198, 294, 401, 500, 633, 813], noVoice: "", short: "" },
  u08: { youtube: "_ntd-0cpz1Y", mp4: "", duration: "14:44", sections: [0, 89, 182, 275, 365, 498, 629, 743], noVoice: "", short: "" },
  u09: { youtube: "m69QrL1_48U", mp4: "", duration: "15:37", sections: [0, 71, 185, 283, 409, 550, 670, 805], noVoice: "", short: "" },
  u10: { youtube: "1-o55-6-8wI", mp4: "", duration: "15:28", sections: [0, 75, 194, 308, 422, 539, 670, 789], noVoice: "", short: "" },
  u11: { youtube: "7DlkqAbj-Ys", mp4: "", duration: "15:43", sections: [0, 80, 193, 314, 441, 564, 676, 795], noVoice: "", short: "" },
  u12: { youtube: "zbXxwPGSEyw", mp4: "", duration: "15:47", sections: [0, 77, 189, 317, 437, 566, 681, 821], noVoice: "", short: "" },
  u13: { youtube: "QifgRdLSGcE", mp4: "", duration: "15:41", sections: [0, 98, 200, 320, 436, 548, 671, 777], noVoice: "", short: "" },
  u14: { youtube: "zwxG9-QuHug", mp4: "", duration: "15:52", sections: [0, 84, 204, 304, 426, 549, 665, 778], noVoice: "", short: "" },
  u15: { youtube: "sJ4kkqZWW6U", mp4: "", duration: "15:39", sections: [0, 72, 186, 308, 424, 532, 696, 804], noVoice: "", short: "" },
  u16: { youtube: "ruFY_U5ZJto", mp4: "", duration: "15:11", sections: [0, 78, 184, 289, 420, 525, 635, 771], noVoice: "", short: "" },
  u17: { youtube: "gJeAX4EclvU", mp4: "", duration: "15:57", sections: [0, 71, 172, 283, 416, 533, 667, 785], noVoice: "", short: "" },
  u18: { youtube: "hvmUFmGP0Wg", mp4: "", duration: "15:52", sections: [0, 81, 187, 338, 440, 560, 673, 809], noVoice: "", short: "" }
};
