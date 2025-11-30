import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

#サイトののurlを代入
start_url = "https://sakuragawanote.com"

base_domain = urlparse(start_url).netloc #-->sakuragawanote.comが代入される

#リンクを探すために巡回するページ一覧
inner_to_visit = [start_url]

#巡回済みの内部リンク
visited_pages = set()

#内部リンク
internal_link=set()
#外部リンク
external_link=set()

internal_link.add(start_url)

#全ページの内部リンク、外部リンクを取得
def get_links():
    #リンクを探すためのリンクがなくなるまで巡回(リンクを探すための巡回)
    while inner_to_visit:

        #リンクの行き先から一つ取り出す(このリンクから他のリンクを探す)
        current_page=inner_to_visit.pop()

        #すでに巡回ずみならスキップ
        if current_page in visited_pages:
            continue

        #現在の巡回リンクを探索済みとして登録
        visited_pages.add(current_page)

        #現在のページの全htmlを取得
        try:
            res=requests.get(current_page)
        except Exception as e:
            print(f"[ERROR]　ページを取得出来ませんでした: {current_page} ({e})")

        soup = BeautifulSoup(res.text, "html.parser")

        #現在のhtmlからaタグを抽出
        for a in soup.find_all('a',href=True):#href=Trueで、hrefがあるものだけ抽出
            a=a['href']#urlだけ取り出す

            #サイトのルートの絶対パスと結合
            joined_url=urljoin(start_url,a)

            #元のサイトのドメイン(sakuragawanote.com)と同じなら、内部リンク
            if base_domain==urlparse(joined_url).netloc:
                internal_link.add(joined_url)
            #違うなら、外部リンク
            else:
                external_link.add(joined_url)

            #巡回済み以外の内部リンクのページを、探索先として追加
            for link in internal_link:
                if link not in visited_pages:
                    inner_to_visit.append(link)

#リンクが生きているかを実際に確認
def confirmation():
    for link in sorted(internal_link):
        try:
            resp=requests.get(link,allow_redirects=True,timeout=5)
            #ステータスコードが400未満ならおk
            if resp.status_code<400:
                print(f"[OK] code={resp.status_code}：({link})")
            else:
                print(f"[NG] code={resp.status_code}：({link})")
        except Exception as e:
            print(f"例外が発生しました: {link}： ({e})")


def is_allowed(robo_text,mypath):
    #許可されたpathのリスト
    allow_rules = []
    #許可されていないpathのリスト
    disallow_rules = []

    #user-agentの項目名が入る
    current_target=None

    #一行ずつ確認する
    for line in robo_text:
        #空白を削除
        line = line.strip()

        #コメントなら読み捨てる
        if not line or line.startswith("#"):
            continue

        #User-agent,Allow,Disallow文以外なら読み捨てる
        if ":" not in line:
            continue

        # fieldには":"の左側、valueには右側が入る。
        # mapはstr.stripをline.splitで分割された両方の要素に適用する
        field, value = map(str.strip, line.split(":", 1))

        # *の時に、別のuser-agent文が出現したら、それ以上は読まない
        if field == "User-agent":
            if current_target !="*":
                current_target=value
            elif current_target=="*":
                break

        elif field == "Allow":
            if current_target=="*":
                allow_rules.append(value)
            else:
                continue
        elif field == "Disallow":
            if current_target=="*":
                disallow_rules.append(value)
            else:
                continue
        else:
            continue

    # 許可されたパス一覧の中に、"*"があるか、または
    # 自分がチェックしたいpath(mypath)が、許可されたパスで始まっていたら、true
    #key=len、は、長さ順にソート、reverse=Falseで、昇順に指定
    for a in sorted(allow_rules, key=len, reverse=False):
        if a=="*":
            return True

        if mypath.startswith(a):
            return True

    # 許可されていないパス一覧の中に、"*"があるか、または
    # 自分がチェックしたいpath(mypath)が、許可されていないパスで始まっていたら、false
    for d in sorted(disallow_rules, key=len, reverse=True):
        if d=="*":
            return False
        if mypath.startswith(d):
            return False

    #それ以外はtrue
    return True

if __name__=="__main__":
    print("---内部リンク---")
    #全ページの内部リンクおよび外部リンクを取得
    get_links()

    #リンクが生きているかを確認
    confirmation()
    
    print()
    print("---外部リンク---")
    for link in sorted(external_links):
        #linkを成分毎に分解
        parsed=urlparse(link)

        #.shcemeでhttpsの部分、.netlocでドメイン部分を取り出す。
        # 最後に/robots.txtを結合してrobots.txt取得のためのpathを作成
        robots_url=parsed.scheme+'://'+parsed.netloc+'/robots.txt'

        #走査先のパスを指定。ルート以下が存在しないなら、/に指定
        mypath=parsed.path or "/"


        try:
            #robots.txtを取得
            resp = requests.get(robots_url, timeout=5)

            if resp.status_code == 200:
                #robo_textには、元のtextが一行毎に一つの要素となったリストが代入される
                robo_text=resp.text.splitlines()
            else:
                robo_text=[]
        except Exception:
            robo_text=[]

        # robots.txtがあれば許可されているかを確認。なければそのままurlのチェックをする。
        if robo_text:
            if not is_allowed(robo_text, mypath):
                print(f"許されませんでした：({link})")
                continue

        #実際にチェックを実行
        try:
            resp = requests.get(link, allow_redirects=True, timeout=4)
            if resp.status_code < 400:
                print(f"[OK] code={resp.status_code}：({link})")
            else:
                print(f"[BROKEN]または、弾かれてる code={resp.status_code}：({link})")
        except Exception as e:
            print(f"[ERROR] ({e}) code={resp.status_code}：({link})")
