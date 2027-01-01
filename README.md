# aie-project-newsfeed

AI関連ニュースをRSSから収集し、講義との関連候補を抽出するツールです。AWS SAMでデプロイすると、毎朝9時（日本時間）にLambdaが記事を収集し、Amazon BedrockのNovaで要約してSlackへ配信します。

## 必要環境

- Python 3.10以上
- RSSフィードへHTTPS接続できる環境
- AWS SAM CLIとAWSアカウント（自動実行をデプロイする場合）
- Bedrockで利用するリージョンのAmazon Nova MicroまたはNova Liteアクセス
- Slack Incoming WebhookとSecrets Managerのシークレット

ローカルでRSS収集を実行するだけなら外部パッケージは不要です。Lambdaデプロイ時は[`requirements.txt`](requirements.txt)のboto3を使用します。

## 実行

リポジトリのルートで実行します。

```bash
python -m src.main
```

既定ではGoogle News RSSを使い、OpenAI、Anthropic、Google、Metaの公式発表と、中国AI企業の発表および関連ニュースを検索します。36Kr JapanのRSSも直接取得します。最大10件を取得し、講義キーワードに一致した講義回と一緒にJSON形式で表示します。

```bash
python -m src.main --feed-url "https://example.com/feed.xml" --limit 5
```

複数のRSSを明示する場合は、`--feed-url` を繰り返します。

```bash
python -m src.main \
  --feed-url "https://example.com/feed.xml" \
  --feed-url "https://another.example/feed.xml" \
  --limit 10
```

既定の中国関連検索には36Krと、中国AI企業（DeepSeek、Alibaba、Baidu、Tencent、ByteDance）の公式ドメインを含めています。36Kr Japanの直接RSSも検索語AIで取得します。RSS URLを省略した場合、`NEWS_RSS_URL` 環境変数があれば従来どおりそのURLのみを使用し、なければ既定の複数ソースを使います。複数フィード間ではURL重複を除き、記事が一つのフィードに偏らないように統合します。各記事の`source`にRSSが示す発行元、または取得元ホスト名を出力します。ネットワークやRSSの取得・解析に失敗した場合はエラーを表示して終了します。

## 毎朝の自動収集とSlack配信

[`template.yaml`](template.yaml)はAWS LambdaとEventBridge Schedulerを定義します。スケジュールは`Asia/Tokyo`の毎朝9:00です。Lambdaは既定で最大10件を収集し、Amazon Nova Liteで日本語の要約を作成して、記事リンクとともにSlackへ投稿します。Nova Microはデプロイ時に選択できます。

1. SlackでIncoming Webhookを作成します。
2. AWS Secrets ManagerにSecretStringが次の形式のシークレットを作成します。Webhook URLはコードやREADMEに記載しないでください。

   ```json
   {"webhook_url":"https://hooks.slack.com/services/REPLACE/THIS"}
   ```

3. BedrockでNova LiteまたはNova Microが利用可能なAWSリージョンを選び、モデルアクセスを有効にします。
4. リポジトリのルートでデプロイします。ガイドに従い、Secrets ManagerのARNとモデルIDを指定してください。

   ```bash
   sam build
   sam deploy --guided
   ```

`BedrockModelId`は`amazon.nova-lite-v1:0`または`amazon.nova-micro-v1:0`、記事件数は`ArticleLimit`（1〜20）で設定できます。実行結果と失敗理由はCloudWatch Logsで確認できます。デプロイにはAWS側でLambda、EventBridge Scheduler、IAMロールを作成する権限が必要です。

## 講義データ

全13回の講義名とキーワードは [`lectures.json`](lectures.json) で管理します。RSS記事のタイトルと概要にキーワードが含まれる講義を候補として表示します。このキーワード判定は初期フィルターであり、講義との意味的な関連性を保証するものではありません。

## テスト

```bash
python -m unittest discover -s tests -v
```

## 今後の拡張

1. 配信済み記事を永続化して、実行間の重複配信を防止
2. 人手評価データを使った関連性・要約品質の測定

秘密情報やWebhook URLはリポジトリに保存せず、AWSへ移行する際はSecrets Manager等で管理してください。

# 作成過程
12/31 
・リポジトリ(https://github.com/Bonforger/aie-project-newsfeed)の作成
・AWSの利用環境の確認
・必須要件を読み込ませたうえでのMVPの作成（実行すると、RSSからニュースを取得し、タイトルや概要に含まれるキーワードを使って、関連しそうな講義回を表示します。講義データはlectures.jsonで管理）
・python -m src.main での動作の確認
・RSS収集範囲
当初の収集範囲は、collect_news.pyの設定上、次のとおりでした。
情報源：Google NewsのRSS
検索語：AI
言語・地域設定：日本語・日本向け（hl=ja&gl=JP&ceid=JP:ja）
取得件数：最大10件。--limitで変更可能
取得項目：タイトル、URL、公開日時、概要
記事本文：取得していません
対象期間や媒体の限定：設定していません。公式サイトだけに限定する設定もありません

1/1
・AI関連ニュースの情報ソースとして、OpenAI,Anthropic,Google,Metaなどの公式プレスリリース、中国関係でのニュースソースはhttps://36kr.jp/やその引用元を含めた形で収集するように変更
・SlackでWorkspace　AIE最終課題_Bonforgerを作成。WorkSpace内にai_newsチャンネルを作成。
・Slack API にアクセスする。⇒「Create New App」でアプリを作成する。⇒「Incoming Webhooks」を有効にする。⇒#ai-news チャンネルへの投稿を許可する。⇒Webhook URLを取得する。
・Webhook URLとAWSアカウントとの連動で止まる
