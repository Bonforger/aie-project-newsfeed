# aie-project-newsfeed

AI関連ニュースを収集し、講義との関連候補を抽出するMVPです。まずRSS取得とキーワード判定をローカルで確認し、その後にBedrockによる評価・解説生成やSlack配信を追加します。

## 必要環境

- Python 3.10以上
- RSSフィードへHTTPS接続できる環境

外部パッケージは不要です。

## 実行

リポジトリのルートで実行します。

```bash
python -m src.main
```

Google NewsのRSSから最大10件を取得し、講義キーワードに一致した講義回と一緒にJSON形式で表示します。別のRSSを使う場合はURLを指定できます。

```bash
python -m src.main --feed-url "https://example.com/feed.xml" --limit 5
```

RSS URLを省略した場合は、`NEWS_RSS_URL` 環境変数があればその値を使い、なければGoogle NewsのAI関連RSSを使います。ネットワークやRSSの取得・解析に失敗した場合はエラーを表示して終了します。

## 講義データ

全13回の講義名とキーワードは [`lectures.json`](lectures.json) で管理します。RSS記事のタイトルと概要にキーワードが含まれる講義を候補として表示します。このキーワード判定は初期フィルターであり、講義との意味的な関連性を保証するものではありません。

## テスト

```bash
python -m unittest discover -s tests -v
```

## 今後の拡張

1. Bedrockで候補記事の関連度を評価し、日本語の要約・学習ポイントを生成
2. Slack Webhookへの配信と配信済み記事の重複防止
3. Lambda、EventBridge Scheduler、Secrets Managerへのデプロイ
4. 人手評価データを使った関連性・要約品質の測定

秘密情報やWebhook URLはリポジトリに保存せず、AWSへ移行する際はSecrets Manager等で管理してください。

# 作成過程
12/31 
・リポジトリ(https://github.com/Bonforger/aie-project-newsfeed)の作成
・AWSの利用環境の確認
・必須要件を読み込ませたうえでのMVPの作成（実行すると、RSSからニュースを取得し、タイトルや概要に含まれるキーワードを使って、関連しそうな講義回を表示します。講義データはlectures.jsonで管理）
・python -m src.main での動作の確認
・RSS収集範囲
現在の収集範囲は、collect_news.pyの設定上、次のとおりです。
情報源：Google NewsのRSS
検索語：AI
言語・地域設定：日本語・日本向け（hl=ja&gl=JP&ceid=JP:ja）
取得件数：最大10件。--limitで変更可能
取得項目：タイトル、URL、公開日時、概要
記事本文：取得していません
対象期間や媒体の限定：設定していません。公式サイトだけに限定する設定もありません