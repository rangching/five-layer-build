// 互動實驗室（由 site_add_lab.py 自動寫入，也可以手動改）
// unit：對應 content.js 的單元 id；file／poster：相對網站根目錄的路徑
window.LABS = [
  {
    "id": "layer_sorter",
    "unit": "u01",
    "title": "技術歸層器與多步可靠度",
    "desc": "把 12 張技術卡放進五層，分清楚哪些值得學透；再看每步九成可靠的工作，連做幾步會剩多少。",
    "tips": [
      "拖曳卡片，或點一層，也可以按鍵盤 1 到 5",
      "切到「多步可靠度」，把 p 調到 95％、n 調到 10",
      "把重做次數從 0 調到 1，看兩條線之間差多少"
    ],
    "file": "labs/layer_sorter.html",
    "poster": "labs/layer_sorter.jpg",
    "tool": "lab"
  },
  {
    "id": "ontology_editor",
    "unit": "u03",
    "title": "規則編輯器：擋得住錯的回報嗎？",
    "desc": "改欄位規則和狀態轉換，看 5 筆回報誰通過、誰被擋。規則太鬆，錯的會混進來。",
    "tips": [
      "點表格開關一條路，狀態圖會跟著變",
      "點錯誤原因，會跳到擋住它的那條規則",
      "換成產線、河川、農業、車況或照護，只有名詞和類別清單會換"
    ],
    "file": "labs/ontology_editor.html",
    "poster": "labs/ontology_editor.jpg",
    "tool": "lab"
  },
  {
    "id": "task_scheduler",
    "unit": "u05",
    "title": "任務排程器：多一個人會快多少？",
    "desc": "改 9 個任務的工時、先後順序和人數，看甘特圖重排。人加到某個數量後，就不會更快了。",
    "tips": [
      "按 1 到 4 人，比較完工時間",
      "點圖上的任務，改它的工時和要等誰",
      "讓 T1 也要等 T9，看看互相等待會怎樣"
    ],
    "file": "labs/task_scheduler.html",
    "poster": "labs/task_scheduler.jpg",
    "tool": "machine"
  },
  {
    "id": "diff_review",
    "unit": "u07",
    "title": "差異審查台：放行還是退回？",
    "desc": "看 8 段 AI 改過的程式，每段都有白話說明。判斷哪些藏著風險，最後看命中率和誤報率。",
    "tips": [
      "先讀「你交代的事」，再看它實際改了什麼",
      "退回時要選一個理由",
      "判完按「重判一次」，試試全部退回會怎樣"
    ],
    "file": "labs/diff_review.html",
    "poster": "labs/diff_review.jpg",
    "tool": "machine"
  },
  {
    "id": "mutation_lab",
    "unit": "u08",
    "title": "變異測試場：測試抓得到錯嗎？",
    "desc": "把程式故意改壞 13 次，勾選測試，瀏覽器真的執行一遍。覆蓋率 100％，也可能只抓到兩個錯。",
    "tips": [
      "點一個「漏掉」的變異體，看它改了哪裡",
      "切到「看程式」，看每一行跑過幾次",
      "用最少的測試把變異分數拿到 100％"
    ],
    "file": "labs/mutation_lab.html",
    "poster": "labs/mutation_lab.jpg",
    "tool": "machine"
  },
  {
    "id": "retry_sim",
    "unit": "u11",
    "title": "重試模擬器：送到了，還是送了兩次？",
    "desc": "調失敗機率、次數和等待時間，看一則通知的經過，以及 1000 則的成功率和重複通知。",
    "tips": [
      "打開「冪等鍵」，看重複通知變成幾份",
      "在「1000 則」點一格，看那一則的經過",
      "切到「同時重試」，比較有沒有抖動的差別"
    ],
    "file": "labs/retry_sim.html",
    "poster": "labs/retry_sim.jpg",
    "tool": "machine"
  },
  {
    "id": "rule_of_two",
    "unit": "u12",
    "title": "三選二權限模擬器",
    "desc": "開關助理的工具，看一則藏了指令的回報能走到哪裡。三種能力都打開時，路就通了。",
    "tips": [
      "關掉任何一種能力，看橘色的路斷在哪一扇門",
      "三項都開，比較「人工確認」和「切成兩段」斷開的位置",
      "切到「8 種組合」，看每一種還剩下什麼風險"
    ],
    "file": "labs/rule_of_two.html",
    "poster": "labs/rule_of_two.jpg",
    "tool": "lab"
  },
  {
    "id": "agent_reliability",
    "unit": "u13",
    "title": "代理人可靠度模擬",
    "desc": "步數變多，全部做對的機會怎麼掉？公式和一萬趟模擬放在同一張圖，再比較換模型和加檢查。",
    "tips": [
      "把「檢查抓到錯」調到 0％，看重做還有沒有用",
      "把「最多重做」調到 0，看紅色那塊怎麼變",
      "切到「換模型還是加檢查」，找出新模型要多準才會贏"
    ],
    "file": "labs/agent_reliability.html",
    "poster": "labs/agent_reliability.jpg",
    "tool": "lab"
  },
  {
    "id": "judge_calibrator",
    "unit": "u14",
    "title": "AI 評審校準器",
    "desc": "一致率 90％，卻漏掉 8 題不合格中的 5 題。拖門檻看 TPR 和 TNR，再把通過率校正回來。",
    "tips": [
      "直接左右拖圖上的橘線",
      "按「一致率陷阱」和「兩邊都顧」，兩次的一致率都是 90％",
      "切到「校正通過率」，看標註題數怎麼影響估計範圍"
    ],
    "file": "labs/judge_calibrator.html",
    "poster": "labs/judge_calibrator.jpg",
    "tool": "lab"
  },
  {
    "id": "score_planner",
    "unit": "u18",
    "title": "評分權重試算器",
    "desc": "替作品打分數，照官網公布的權重算總分，再看下一小時投在哪一項最划算。時數模型是本課的練習，不是官方算法。",
    "tips": [
      "拖橫條上的圓點改自評，按＋－分配時數",
      "先按「平均分配」，再按「全部投最划算」，比較總分",
      "換一個賽事，看同樣的作品該補哪一項"
    ],
    "file": "labs/score_planner.html",
    "poster": "labs/score_planner.jpg",
    "tool": "lab"
  }
];
