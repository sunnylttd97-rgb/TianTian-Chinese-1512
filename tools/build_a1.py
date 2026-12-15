"""Chép nguyên văn Band A đề 1 (đọc + nghe) thành tt/data/official/A1.json."""
import json
from pathlib import Path

STYLE = "Photorealistic photograph, natural light, everyday life in Taiwan, Taiwanese people, clean simple composition, no text, no watermark."
def ph(id_, desc):
    return {"id": id_, "prompt": f"{desc}. {STYLE}"}

# ---------------- ĐỌC ----------------
sentpic = [
 ("小王和朋友們一起在游泳池游泳。", ["Three young friends swimming together in an outdoor swimming pool, one on a swim ring", "Three teenage boys playing basketball on an outdoor court", "One young man swimming alone in an empty swimming pool"], 0),
 ("他喜歡在吃飯的時候看雜誌。", ["A young man and woman eating at a table, each reading an open magazine while eating", "A young man and woman eating at a table and chatting to each other", "A young man and woman eating at a table while watching TV"], 0),
 ("咖啡店裡一個客人也沒有。", ["An empty coffee shop with only the barista behind the counter, no customers", "A coffee shop with one customer sitting at a table and a barista at the counter", "A coffee shop with a woman customer ordering at the counter"], 0),
 ("小明自己騎機車去市場，幫媽媽買菜。", ["A young man riding a bicycle on a street", "A young man riding a scooter with a woman passenger, both wearing helmets", "A young man riding a scooter alone on a street in Taiwan"], 2),
 ("他平常吃完晚餐後喜歡到公園散步。", ["A man walking slowly in a park at night, street lamp on, moon in the sky", "A man walking in a park in bright daytime sunshine", "A man jogging fast in a park at night under a street lamp"], 0),
 ("醫生正在病房裡和病人說話。", ["A doctor in a white coat talking with a patient lying in a hospital bed", "A doctor talking with a woman visitor standing beside an empty hospital bed", "A doctor talking with a nurse holding a clipboard in a hospital ward"], 0),
 ("下大雨了，所以很多人都在買雨衣。", ["Several people running in heavy rain covering their heads with their hands", "People in a line at a shop counter buying umbrellas", "People lining up at a shop counter buying raincoats"], 2),
 ("今天天氣很冷，小月不只穿長褲，還穿了外套。", ["A young woman wearing a coat and a long skirt", "A young woman wearing a coat and long trousers", "A young woman wearing a sweater and long trousers, no coat"], 1),
 ("小明比妹妹高，也比爸爸高。", ["A family photo: a teenage boy who is shorter than his father but taller than his little sister", "A family photo: a teenage boy, his father and his little sister; the boy is the same height as the father", "A family photo: a tall teenage boy who is taller than both his father and his little sister"], 2),
 ("到第二個路口以前，會先經過一家銀行。", ["A street map seen from above: a bank is located after the second intersection", "A street map seen from above: a hospital near the first intersection, no bank", "A street map seen from above: a bank on the corner before the second intersection"], 2),
 ("小美想要一雙鞋子，但是收到了一雙襪子。", ["A girl opening a gift box and finding a pair of slippers, looking puzzled", "A girl opening a gift box and finding a pair of shoes", "A girl opening a gift box and finding a pair of socks, looking disappointed"], 2),
 ("爸爸使用信用卡買了一台照相機。", ["A camera next to a credit card on a shop counter", "A camera next to some paper banknotes on a shop counter", "Framed family photos next to a credit card"], 0),
 ("這些家具都壞了。", ["Rotten fruit (bananas, watermelon, apples) on a table", "Broken cups, bowls and plates on a table", "A broken sofa, a broken lamp and a broken small table in a living room"], 2),
 ("同學們都在教室裡做作業，所以很安靜。", ["Students quietly writing homework at their desks in a classroom", "Students chatting loudly at their desks in a classroom", "An empty classroom with open notebooks on the desks"], 0),
 ("如果你常常看新聞節目，就能知道很多新消息。", ["Newspapers spread out on a table", "A TV screen showing a news anchor presenting the news", "A radio on a table playing a program"], 1),
]
picsent = [
 (ph("A1R-16", "A teacher writing Chinese characters on a blackboard in front of three students sitting at desks in a classroom"), ["教室裡有四位學生。", "教室裡面有三位老師。", "林老師正在上中文課。"], 2),
 (ph("A1R-17", "Four young friends sitting around a round table with dishes of food and bottles of drinks, eating and drinking"), ["這裡一共有六個人。", "他們又吃菜又喝飲料。", "所有的人都正用著筷子。"], 1),
 (ph("A1R-18", "Two boys playing basketball on a court while a girl sits on the grass nearby with a paper shopping bag on the ground"), ["女孩站在草地上。", "地上有一個袋子。", "男孩們正在踢足球。"], 1),
 (ph("A1R-19", "A young man carrying a wooden chair out through the doorway of a room, walking away from the window"), ["他把椅子搬出去。", "他把椅子搬進房間來。", "他把椅子放在窗戶下面。"], 0),
 (ph("A1R-20", "A mother hanging washed clothes on a clothesline outside, a child holding a laundry basket, the father relaxing in a chair reading with a drink"), ["孩子在玩水。", "媽媽在弄衣服。", "爸爸在打掃家裡。"], 1),
]
notices = [
 ("好吃的菜怎麼做？\n① 洗菜洗 2 分鐘。\n② 用一個鍋子煮熱水，然後在熱水裡放一點油和鹽。\n③ 把青菜放進熱水裡 30 秒以後拿起來，就可以吃了。", ["要先煮菜再放鹽。", "做這道菜用不了多少時間。", "這個方法教你怎麼烤青菜。"], 1),
 ("圖書館使用時間\n六月一號到八月三十一號\n星期一到星期五\n上午九點～十二點\n下午一點～五點\n◎只有元平大學的學生可以用圖書館\n　　　　　　　　元平大學", ["誰都可以進去這間圖書館。", "圖書館中午休息一個小時。", "只有一個月可以進去圖書館。"], 1),
 ("小美，妳好：\n　不好意思，麻煩妳幫我問一件事，我想找女學生和我一起住。我家樓下是市場，附近有好幾間學校。\n　　　　　　　　白小姐", ["白小姐要找一間好學校。", "白小姐想和小美一塊兒住。", "從白小姐家到市場很方便。"], 2),
 ("李大明：\n今天早上，我在辦公室裡沒看到你，所以留言給你，看到以後，請打電話給我。\n我想知道：兩個小時後，我要去哪裡開會？\n　　　　　　　　王華\n　　　6月11日上午十點", ["李大明留言給王華。", "王華中午要去開會。", "王華打電話給李大明。"], 1),
 ("林先生，你好！\n你買的書已經到了，拿書時請記得給錢。\n有問題請打給\n陳小姐\n0912345678", ["拿書時要先給錢。", "陳小姐買了一些書。", "林先生把書寄出去了。"], 0),
 ("今天下午請假，\n送媽媽去醫院，\n不在辦公室。\n如果有事找我請留言，\n我下班前一定會回來。\n　　　　　　王明", ["王明下午在辦公室。", "王明的媽媽在醫院。", "王明已經下班回家。"], 1),
 ("白天騎車就開燈\n開燈以後，\n看得更清楚\n騎車更安全\n交通警察\n關心您！", ["警察要大家看清楚紅綠燈。", "警察要大家騎車戴著安全帽。", "警察要大家不只晚上騎車開燈。"], 2),
 ("公車車票價格\n▶ 0-12歲　一半的價格\n▶ 12-65歲　20元\n▶ 65歲-　不用錢\n★ 慶祝國家的生日，十月十日搭公車，所有人都不用錢。", ["每個人坐車都需要付錢。", "十月十日坐車不用買車票。", "國家生日那天沒有公車服務。"], 1),
 ("火車班次｜出發時間｜起點 → 目的地\n556｜08:00｜高譚市 → 新城\n9210｜13:10｜高譚市 → 舊城\n34｜17:40｜高譚市 → 上城", ["中午以後才有車子到舊城。", "可以搭 34 號火車到舊城去。", "只有下午才有到新城的火車。"], 0),
 ("學生餐廳需要服務員\n工作時間：週一到週六　上午九點到下午兩點\n每個月一萬八千元，有打工經驗的人多兩千元。\n如果你有興趣，請直接到餐廳找陳先生。\n餐廳電話：1234-5678\n餐廳地址：○○市○○路○號", ["這裡的服務員每天都要上班。", "經驗多的人可以拿比較多的錢。", "有興趣的人可以給陳先生打電話。"], 1),
]
gaps = [
 ("冬天快到了，小王想買一＿＿黑色大衣。", ["付", "件", "條"], 1),
 ("小李今天有時間，所以下午和小王＿＿去商店買衣服。", ["剛才", "一起", "經常"], 1),
 ("小王看到很多好看的大衣，他每一件＿＿想買。", ["都", "快", "先"], 0),
 ("這些大衣太貴了，＿＿便宜一點，小王就一定會買。", ["或是", "不但", "要是"], 2),
 ("他們＿＿了一個下午還沒＿＿到想要的衣服，下次再買吧。", ["撿…撿…", "找…找…", "收…收…"], 1),
 ("星期日下午，書店裡的人＿＿多。", ["非常", "正在", "一點"], 0),
 ("要開學了，很多書都在特價。字典現在＿＿賣三百五十元。", ["每", "最", "只"], 2),
 ("買兩本書比較便宜，＿＿五百元。", ["總是", "一共", "只好"], 1),
 ("因為這裡的書都不貴，＿＿人很多。", ["雖然", "所以", "可是"], 1),
 ("這學期他要上法文課，他應該＿＿法文字典。", ["賣", "付", "買"], 2),
]
group_imgs = {31: ph("A1R-G1", "Two young men shopping in a clothing store full of coats, jackets and hats, one pointing at a black winter coat"),
              36: ph("A1R-G2", "A busy bookstore with SALE signs, a price card '一本300元 兩本500元' and stacks of dictionaries on a counter, a few customers browsing")}
para = {"text": "王明五歲的時候在自己家前面，被 (41) 帶走了。他最近和朋友說他很 (42) ，他很希望爸爸知道他大學畢業了。他的朋友聽了以後就上網 (43) ，最後，王明真的找到他的爸爸了。他爸爸說這些年 (44) ，沒想到是王明先找到他。他們 (45) ，也很感謝大家的幫忙。",
        "opts": ["想他的爸爸", "請大家幫忙", "不認識的人", "兩人都很高興", "他不想去找王明", "他一直在找王明"], "answers": [2, 0, 1, 5, 3]}
read = [
 ("小明的好朋友問他晚上要不要一起去參加舞會，小明不想去。因為他的感冒才剛好，又加上快考試了，他得讀很多書，而且每天早上也需要去咖啡廳上班。如果晚上還要跟朋友一起出去玩，那就真的太累了。",
  "為什麼小明不去參加舞會？", ["因為他生病了", "因為他想要休息", "因為他得去工作", "因為他喜歡在家看書"], 1),
 ("小王總是非常認真，功課也不錯，但是他因為生病，請了好幾天的假。雖然病一好就馬上讀書，他還是讀不懂中文課本裡的一些句子，而且還有很多語法不了解。明天就要考試了，他非常擔心，現在他也只能希望考試不會太難。",
  "為什麼小王覺得考試可能考不好？", ["他本來成績就不好", "他的身體還沒恢復", "他準備得還不夠好", "他聽說考試非常難"], 2),
 ("今天小華收到了小美的明信片，明信片裡介紹了日本的食物、天氣和她的學校生活，小美還邀請小華到她家玩、認識她在日本的朋友。小華想了想，雖然她很想去，但是三月臺灣的學校已經開學了，於是她寫了明信片給小美，告訴她雖然那個時間不能去，但是暑假的時候可以去參觀她的學校，到時候再買好吃點心過去。",
  "這篇文章告訴我們什麼事？", ["小美現在在臺灣", "小華三月要去日本", "小美很想吃好吃的點心", "小華暑假的時候要去找小美"], 3),
 ("小月和媽媽去買衣服的時候，看到了一條漂亮的裙子，小月很喜歡那條裙子的樣子，但是太貴了，所以小月想跟媽媽討論以後再決定要不要買。當他們在討論的時候，一位客人看到了小月手上的裙子，就問老闆裙子多少錢，老闆回答了，還說裙子只剩最後這條白色的了，以後也不會再有了。小月聽到老闆說的話以後，馬上買了那條裙子。",
  "為什麼小月決定買那條白色的裙子？", ["因為小月只喜歡白色的裙子", "因為那條裙子的價格太便宜了", "因為以後就買不到那條裙子了", "因為小月的媽媽要她買那條裙子"], 2),
 ("大同想要給家裡更好的生活，所以從南部北上工作，但是北部的東西太貴了，他週末的時候得在公司加班才能賺更多的錢。雖然賺了很多錢，可是一年才能回家一次，這讓跟家人感情很好的他覺得很傷心。",
  "大同為什麼不常回家呢？", ["他的事情很多", "他沒有錢回家", "他跟家人的關係不好", "他覺得南部東西很貴"], 0),
]

# ---------------- NGHE ----------------
L1 = ["Three classmates sitting at a desk writing homework together", "A man playing tennis, about to hit a serve", "A woman cooking in a home kitchen, cutting vegetables, a pot on the stove",
      "A man holding his stomach, looking sick and in pain", "Fruit on a table: bananas, a pineapple, apples and grapes", "A man in an office talking on the phone, papers on his desk",
      "At a post office: a man talking on a wall payphone while a little girl puts a letter into the mail slot, a clerk behind the counter window", "Two pens and a thick book on a desk",
      "A family sitting in a living room watching TV, snacks on a coffee table, a small dog on the floor", "A brown horse and two black-and-white dairy cows standing on a farm"]
L2 = [
 ["An old man eating noodles from a bowl with chopsticks, wiping sweat", "A young boy eating noodles from a bowl with chopsticks, wiping sweat", "A young boy eating rice from a bowl with chopsticks"],
 ["Two students with backpacks walking toward a museum building", "Two students with backpacks at an amusement park with a Ferris wheel", "Two students with backpacks at a zoo with a giraffe, lion and bear"],
 ["In a café, a waiter and a woman customer; a slice of cake on a plate with a fork beside it; she is asking for a fork", "In a café, a waiter and a woman customer; an ice cream sundae on the table; she is asking for a spoon", "In a café, a waiter and a woman customer; a slice of cake on a plate; she is asking for a spoon"],
 ["A broken telephone on the floor", "A broken mobile phone on the floor", "A broken desktop computer and keyboard"],
 ["A girl with short black hair", "A boy with short hair", "A girl with short black hair wearing glasses"],
 ["People waiting in line at a pharmacy counter", "People waiting in line at a clothing store", "People waiting in line at a fruit stall"],
 ["A plate with steak and a fried egg", "A hamburger on a plate", "A plate of fresh green vegetables"],
 ["A magazine left on the edge of a bathroom sink", "A magazine on a sofa in a living room", "A magazine on a bed in a bedroom"],
 ["A refrigerator with a framed picture hanging on the wall above it", "A refrigerator with a framed picture standing on top of it", "A refrigerator with a picture stuck on its door"],
 ["A girl playing a grand piano", "A girl playing a guitar", "A girl playing a harp"],
 ["Two office workers talking in an office during the day, sunlight in the window", "Two office workers talking in an office at night, moon in the window", "One office worker working alone at a computer at night"],
 ["A man and a woman fighting physically", "A man and a woman chatting happily", "A man and a woman arguing angrily"],
 ["A man giving a presentation to an audience in front of a whiteboard", "A man reading papers while sitting on a sofa at home with a laptop", "A man showing a document to a colleague in an office"],
 ["A house by a river on flat land", "A house by a wide river near the sea", "A house among mountains"],
 ["A wet shirt hanging on a hanger to dry", "Ironing a shirt with a steam iron", "Washing clothes by hand in a basin of soapy water"],
 ["A young man in sunglasses under hot sunshine", "A young man relaxing on a beach chair under an umbrella", "A young man in a wool hat and scarf, feeling cold"],
 ["A young tourist with a suitcase walking past a big map of Taiwan", "An open Taiwan travel guidebook showing Taipei 101 and bubble tea", "A computer screen showing Taiwan travel information"],
 ["A row house: a woman looking out of an upstairs window while a boy throws trash into a bin downstairs", "A row house: a boy and a girl standing outside messy doors with trash on the ground", "A row house: a boy throwing a bag of trash from upstairs onto a man below"],
]
L3 = [
 ["An analog wall clock showing 2:30", "An analog wall clock showing 3:00", "An analog wall clock showing 3:30"],
 ["Three bookshelves numbered 1, 2, 3 with an arrow pointing at shelf 1", "Three bookshelves numbered 1, 2, 3 with an arrow pointing at shelf 2", "Three bookshelves numbered 1, 2, 3 with an arrow pointing at shelf 3"],
 ["At a café counter, a woman holding money, a slice of cake and a cup of coffee, a man beside her; a coffee poster on the wall", "At an ice cream shop counter, a woman holding money and a man beside her, nothing in their hands yet; an ice cream poster on the wall", "At an ice cream shop counter, a woman holding money and an ice cream cone, the man also eating an ice cream cone"],
 ["A family of four standing in front of a building", "A family hiking in the mountains", "A family on a boat at sea"],
 ["A mug of beer with foam", "A paper cup of cola with a straw", "A cup of hot tea"],
 ["A woman cleaning a messy bedroom", "A woman sitting on the floor of a messy room crying", "A woman working at a tidy desk in an office"],
 ["A snowy mountain with pine trees", "A sunny beach with calm sea", "Heavy rain falling from dark clouds"],
 ["Two people talking on the telephone", "A person drawing a portrait", "A boy holding a letter"],
 ["A set of paintbrushes in a roll-up case", "Several loose paintbrushes", "Three tubes of paint"],
 ["A radio", "An old TV showing a program", "A computer screen showing a video"],
 ["A woman walking alone in a forest", "Friends chatting and drinking at a party", "People watching a movie in a cinema"],
 ["Two office workers giving a presentation with a chart", "A man asleep at his desk with piles of papers", "A man driving a car"],
]
L4 = [["因為他想睡覺", "因為他想運動", "因為他不想上班", "因為他起不了床"],
      ["她旅行時不小心掉了東西", "她旅行時有些想去的地方沒去", "她覺得旅行時最麻煩的是交通", "她覺得旅行最重要的是風景漂亮"],
      ["她怕考得不好", "她的成績不好", "她沒參加考試", "她怕題目寫不完"],
      ["想請他搬家", "想請他吃飯", "介紹女朋友給他", "請他注意聲音的大小"],
      ["她習慣在不同的時間睡覺", "她每天都是這個時間起床", "她認為睡覺對健康有影響", "她不覺得自己很晚才睡覺"],
      ["他剛從海邊回來", "他喜歡夏天去海邊玩", "他給這位小姐買了褲子", "他約了這位小姐明天去運動"],
      ["她不想請這位先生吃蛋糕", "她想幫這位先生慶祝生日", "她要朋友來參加舞會就好", "她想要大家一起唱生日歌"],
      ["她想拿商店送的東西", "她最近很想花錢買東西", "她想要這位先生送她禮物", "她想和這位先生一起去逛街"],
      ["這位先生今天想留在家裡", "這位小姐怕自己太晚回家", "他們兩人今天都想看棒球比賽", "他們已經買完衣服回家休息了"],
      ["她要把錢還給客人", "東西賣出去就不能換了", "她沒有東西可以換給客人", "沒有發票，就不能換東西"]]


# Đáp án phần nghe (giải theo kịch bản chính thức "đáp án đề 1") và kịch bản
L_ANS = "ABBCABABAB" + "BACBCBCAABBCBCACAC" + "ABCCCACAABBB" + "AAADDDCAAD"
SCRIPT_PDF = Path("/home/claude/exam/keys/A/đáp án đề 1.pdf")


def parse_script():
    import re
    import pypdfium2 as pdfium
    if not SCRIPT_PDF.exists():
        return {}
    d = pdfium.PdfDocument(str(SCRIPT_PDF))
    t = "\n".join(d[i].get_textpage().get_text_range() for i in range(len(d))).replace("\r\n", "\n")
    t = t.split("\n1.\n男 妳想吃什麼")[0]  # bỏ phần dư cuối file
    t = re.sub(r"第[一二三四]部分 \S+\n", "", t)
    out = {}
    for m in re.finditer(r"(?m)^(\d{1,2})\.\s*\n?(.*?)(?=^\d{1,2}\.\s*$|^\d{1,2}\.\s+提問|\Z)", t, re.S):
        n = int(m.group(1)); body = m.group(2).strip()
        lines = []
        for ln in body.split("\n"):
            ln = ln.strip()
            if not ln:
                continue
            mm = re.match(r"^(男|女|提問)\s*(.*)$", ln)
            if mm:
                lines.append(["" if mm.group(1) == "提問" else mm.group(1), mm.group(2)])
            elif re.match(r"^\([ABC]\)", ln):
                lines.append(["opt", re.sub(r"^\([ABC]\)\s*", "", ln)])
            elif lines:
                lines[-1][1] += ln
        out[n] = lines
    return out


def build():
    T = {"id": "OFF-A1", "band": "A", "official": True,
         "title": {"zh": "華語文能力測驗 入門基礎級 模擬試題 第一回", "vi": "Band A · Đề mẫu số 1 (nguyên văn)", "en": "Band A · Official sample test 1"},
         "listening": {"time": 60, "parts": []}, "reading": {"time": 60, "parts": []}}
    I = json.load(open(Path(__file__).parent / "instr_a.json", encoding="utf-8"))
    LS = T["listening"]["parts"]
    LS.append({**I["L1"], "type": "picq", "from": 1, "to": 10, "repeat": 1, "items": [
        {"audio": f"A1/1-{i+1:02d}.mp3", "img": ph(f"A1L-{i+1:02d}", d), "q": "", "o": ["", "", ""], "a": -1} for i, d in enumerate(L1)]})
    LS.append({**I["L2"], "type": "dlgpic", "from": 11, "to": 28, "repeat": 1, "items": [
        {"audio": f"A1/2-{11+i:02d}.mp3", "o_img": [ph(f"A1L-{11+i:02d}{'ABC'[k]}", d) for k, d in enumerate(opts)], "o": ["", "", ""], "a": -1} for i, opts in enumerate(L2)]})
    LS.append({**I["L3"], "type": "dlgpic", "from": 29, "to": 40, "repeat": 1, "items": [
        {"audio": f"A1/3-{29+i:02d}.mp3", "o_img": [ph(f"A1L-{29+i:02d}{'ABC'[k]}", d) for k, d in enumerate(opts)], "o": ["", "", ""], "a": -1} for i, opts in enumerate(L3)]})
    LS.append({**I["L4"], "type": "dlgtxt", "from": 41, "to": 50, "repeat": 1, "items": [
        {"audio": f"A1/4-{41+i:02d}.mp3", "o": o, "a": -1} for i, o in enumerate(L4)]})
    RS = T["reading"]["parts"]
    RS.append({**I["R1"], "type": "sentpic", "from": 1, "to": 15, "items": [
        {"s": s_, "o_img": [ph(f"A1R-{i+1:02d}{'ABC'[k]}", d) for k, d in enumerate(opts)], "o": ["", "", ""], "a": a} for i, (s_, opts, a) in enumerate(sentpic)]})
    items = [{"img": img, "o": o, "a": a} for img, o, a in picsent] + [{"notice": n, "o": o, "a": a} for n, o, a in notices]
    RS.append({**I["R2"], "type": "picsent", "from": 16, "to": 30, "items": items})
    RS.append({**I["R3"], "type": "gap", "from": 31, "to": 40, "items": [
        {"s": s_, "o": o, "a": a, **({"img": group_imgs[31 + i]} if 31 + i in group_imgs else {})} for i, (s_, o, a) in enumerate(gaps)]})
    RS.append({**I["R4"], "type": "para", "from": 41, "to": 45, **para})
    RS.append({**I["R5"], "type": "read", "from": 46, "to": 50, "groups": [{"text": t, "qs": [{"q": q, "o": o, "a": a}]} for t, q, o, a in read]})
    sc = parse_script()
    num = 1
    for p in LS:
        for it in p["items"]:
            it["a"] = "ABCD".index(L_ANS[num - 1])
            lines = sc.get(num, [])
            opts = [l[1] for l in lines if l[0] == "opt"]
            if p["type"] == "picq" and opts:
                it["o"] = opts
                it["q"] = next((l[1] for l in lines if l[0] == ""), "")
            it["script"] = [l for l in lines if l[0] != "opt"]
            num += 1
    out = Path(__file__).parent.parent / "tt" / "data" / "official" / "A1.json"
    out.write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len(p.get("items", [])) for p in LS + RS)
    print("wrote", out, "items", n)


if __name__ == "__main__":
    build()
