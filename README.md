# Cryspy

## これは何か / なぜ存在するか

このディレクトリは、結晶構造予測ツール **CrySPY**（進化的アルゴリズム/ランダムサーチによる結晶構造探索。PyPI パッケージ `csp-cryspy`(上流 Tomoki-YAMASHITA/CrySPY)、CLI コマンド `cryspy`）を、複数の組成（元素の種類・原子数）にわたって自動的にバッチ実行するための補助スクリプト集です。CrySPY 本体のソースコードはここには含まれておらず、このリポジトリの `.venv` に依存として入る `csp-cryspy`（`.venv/bin/cryspy`）を `subprocess` 経由で呼び出す「ラッパー／ドライバ」です。導入先と版の扱いは「CrySPY の版管理」を参照。

やっていることは大きく3段階です。

1. 探索したい組成の範囲（例: 全原子数 3〜20、元素 Fe/Si/Al）を `input.json`（Python版バッチランナー）または `input.dat`（旧シェル版バッチランナー。`legacy/` に退役済み）で指定する。
2. 組成の全組み合わせを列挙し、組み合わせごとに一時ディレクトリで `cryspy.in` の `natot`/`nat`/`atype`（および `mindist_*`）を書き換えながら `cryspy` コマンドを繰り返し実行する。
3. 各実行結果（`data/`, `cryspy.stat`, `log_cryspy` 等）を組成名のディレクトリ（例: `Fe1Si1Al2/`）に集約し、必要なら `data/init_POSCARS` から CIF ファイルを生成する（`cryspy_make_cifs.py`、pymatgen 使用）。

DFT リポジトリ内での位置づけ: `DFT/STATUS.md` および `DFT/Command/STATUS.md`（両ファイルは将来削除予定）では、`Cryspy` は `MaterialsProject`, `Matlantis` などと並ぶ「解析」系パッケージの一つとして、ディレクトリ命名規約上 `0_Cryspy/` への統一が計画されている程度の言及に留まります。他の DFT/* や Command/* パッケージのコードが `Cryspy` の関数やモジュールを import している箇所はなく（grep で確認済み）、実質的に独立した単体ツールです。将来的にクラスター（Command リポジトリ側）へのデプロイも検討されていますが、現状は未着手です。

`anl-cryspy` コマンド(`src/anl_cryspy/cli.py`)は `generate`(構造探索バックエンド)、`update`(csp-cryspy 更新)、`jobscript`(スケジューラ別ジョブスクリプト生成)を実装済みです。引数なしで起動すると `src/main.py` がサブコマンドの使い方を表示します。

## セットアップ

Python 3.13 以上が必要です（`pyproject.toml` の `requires-python`）。依存関係管理には [uv](https://github.com/astral-sh/uv) を使います。

```bash
cd /Users/tatetsu/GitHub/DFT/Cryspy
uv sync
```

CHGNet（機械学習ポテンシャル）を計算エンジンとして使う場合（`calc_in/ase_in_CHGNet.py`）:

```bash
uv sync --extra chgnet
```

依存ライブラリ:
- 必須: `pymatgen>=2025.10.7`、`csp-cryspy>=1.5.1`(CrySPY 本体。下限のみ指定)
- オプション（`chgnet` extra）: `chgnet>=0.4.0`

## CrySPY の版管理(2026-11-18〜)

- **正の導入先は `Cryspy/.venv` の 1 か所**(`pyproject.toml` の `csp-cryspy>=1.5.1` + `uv.lock`)。`ANL_CRYSPY_VENV` で別 venv を指定可。
  - `anl-cryspy generate` / `anl-cryspy update` は、別環境(例: uv tool の `anl-cryspy` shim)から起動されても `.venv/bin/python` で自分を起動し直す(`ANL_CRYSPY_NO_REEXEC=1` で無効)。
  - `run_cryspy.py` は `CRYSPY_BIN` > `<repo>/.venv/bin/cryspy` > PATH 上の `cryspy` の順に使う(単体コピー先で `.venv` が無ければ PATH)。
  - 旧 `/opt/homebrew/bin/cryspy`(homebrew の python@3.11 に pip で入れた csp-cryspy 1.3.0)は、python@3.11 本体が既に無く起動不能だったため 2026-11-18 に削除した。
- **自動更新**: `anl-cryspy generate` の**新規探索の開始時**に PyPI の最新版を照会し、導入済みより新しければ
  `uv lock --upgrade-package csp-cryspy` → `uv sync --inexact` で `.venv` を更新してから始める。
  - 更新しない場合: `--resume`(再開・完了済み run の再出力)、別の run が実行中(`anl-cryspy generate` の登録 `~/.cache/anl_cryspy/runs/` または `cryspy` プロセスがある)、
    PyPI 照会失敗・オフライン、uv が見つからない。いずれも現在の版で続行し、出力 JSON の `warnings` に記録する。
  - 無効化: `--no-update` または環境変数 `ANL_CRYSPY_AUTO_UPDATE=0`。
  - **uv.lock の自動コミット**: 更新で `uv.lock` が変わったら、**uv.lock だけ**を `deps: csp-cryspy <旧> -> <新> (auto-update)` でコミットする
    (`git add uv.lock && git commit -- uv.lock`。他の変更は巻き込まない。依存が連鎖更新されたら本文に一覧)。**push は自動では行わない(手動)**。
    次の場合はコミットせず警告して探索は続行: git 管理外(配布物)、uv.lock に更新前からの未コミット変更、detached HEAD・rebase/merge 中、
    git の user.name/email 未設定、フック等でコミット失敗。版が変わらなければ何も作らない。コミットできたらハッシュを `.anl_cryspy_version.json` の `auto_update.commit` に記録。
    無効化: `--no-auto-commit` または `ANL_CRYSPY_AUTO_COMMIT=0`(`anl-cryspy update` も同じ)。
  - 手動: `anl-cryspy update`(更新)/ `anl-cryspy update --check [--json]`(照会のみ。exit 0=最新, 1=更新あり, 2=照会失敗)。
- **版の記録(provenance)**: 作業ディレクトリに `.anl_cryspy_version.json`(使った版・自動更新の結果)、out の manifest に `csp_cryspy_version`、
  出力 JSON の `params.csp_cryspy_version` / `params.auto_update` と各構造の `meta.backend_version`。`--resume` で記録と現在の版が違えば(または記録が無ければ)警告する。
- Command 側の日次ダイジェスト(更新通知)とは独立に動く。
- **クラスタ(systemB / systemC、2026-11-18〜)**: Mac と同じく `~/DFT/Cryspy/.venv`(uv、`uv sync --frozen`)に一本化。
  - 配布: Mac から rsync(`--delete` なし、`.git`・`.venv` 除外。宛先は `"${c}:DFT/Cryspy/"`)→ ログインノードで `cd ~/DFT/Cryspy && uv sync --frozen`(systemC は uv が tokio panic することがあり、`UV_CONCURRENT_DOWNLOADS=2 UV_CONCURRENT_INSTALLS=2 TOKIO_WORKER_THREADS=2` を付ける)。
  - `job.sh` は `CRYSPY_BIN`(既定 `~/DFT/Cryspy/.venv/bin/cryspy`)と `RUN_CRYSPY`(既定 `~/DFT/Cryspy/src/run_cryspy.py`)を使う。
  - **計算ノードでは更新しない**: バッチジョブ内(`PBS_JOBID` / `SLURM_JOB_ID` / `PJM_JOBID` / `LSB_JOBID`)では自動更新を飛ばし
    `auto_update=skipped_batch_job` を記録(`ANL_CRYSPY_UPDATE_IN_JOB=1` で解除)。`job.sh` も `ANL_CRYSPY_AUTO_UPDATE=0`。
    ログインノードで新規探索を始める `anl-cryspy generate` は Mac と同じく自動更新し、手動なら `.venv/bin/anl-cryspy update`。
  - **uv.lock の自動コミットはしない**(クラスタは `.git` の無い rsync コピーのため `not a git work tree` で自動的に飛ばす)。
    クラスタで lock が進んだら、Mac 側で更新してコミットし配り直す。版の記録(`.anl_cryspy_version.json`)と `--resume` の警告は有効。
  - 戻し方: `export CRYSPY_BIN=$HOME/.local/bin/cryspy RUN_CRYSPY=$HOME/bin/run_cryspy.py`(旧来の miniconda python3.13 + pip --user の csp-cryspy 1.4.3。削除せず残してある)。

## ファイルマップ / 設定リファレンス

### バッチ実行スクリプト（現行は Python 版のみ。旧シェル版は `legacy/`）

- `src/run_cryspy.py` — Python 製バッチランナー。`input.json` を読み、`ProcessPoolExecutor` で複数組成を並列実行する。CLI引数 `-n`/`--num-workers` または環境変数 `CRYSPY_NUM_WORKERS` でワーカー数を上書き可能（優先順位: CLI引数 > 環境変数 > `input.json` の `num_workers` > デフォルト4）。各組成を `tempfile.TemporaryDirectory()` に `cryspy.in` / `job_cryspy` / `ase_in.py` をコピーして実行し、終わったら `<元素><数>...`（例 `Fe1Si1Al2`）というディレクトリに結果を退避する。全ケース終了後、`makecif: true` なら `cryspy_make_cifs.py` を呼んで CIF を生成する。
- `legacy/runCryspy.sh` — (退役済み)同等の処理をシェルで行っていた旧実装。`legacy/input.dat` を設定に使う。`makeCIF.py` を呼ぶ行があったがそのファイルは存在しないため、現行は `src/run_cryspy.py`(`makecif: true` で `cryspy_make_cifs.py` を呼ぶ)に一本化している。

現行の運用は `src/run_cryspy.py` のみです。

### 設定ファイル

- `input.json` — `run_cryspy.py` 用設定。キー: `elements`（探索する元素リスト）, `natot_min`/`natot_max`（全原子数の探索範囲）, `cryspy_in`（雛形とする `.in` ファイル名）, `num_workers`（並列数）, `makecif`（CIF自動生成の有無）。
- `legacy/input.dat` — (退役済み)旧 `runCryspy.sh` 用設定。
- `cryspy.in` — CrySPY 本体が読む設定ファイルの雛形。`run_cryspy.py` はこのファイルの `natot`/`atype`/`nat`（と `mindist_*`）を組成ごとに書き換えて使う。主要セクション:
  - `[basic]`: `algo`（探索アルゴリズム。`EA`=進化的アルゴリズム, `RS`=ランダムサーチ）, `calc_code = ASE`（構造最適化に ASE を使う）, `tot_struc`（総試行構造数）, `nstage`, `njob`, `jobcmd`, `jobfile`（後述の `job_cryspy` を指す）。
  - `[EA]`（`algo = EA` の場合のみ）: 世代あたりの個体数 `n_pop` と、交叉 `n_crsov` / 入替 `n_perm` / ひずみ `n_strain` / ランダム `n_rand` の内訳（合計が `n_pop` に一致する必要あり、ファイル内コメントに明記）、エリート数 `n_elite`、選択方式 `slct_func`、トーナメントサイズ `t_size`、最大世代数 `maxgen_ea` など。
  - `[structure]`: `natot`（全原子数）, `atype`（元素種）, `nat`（各元素の原子数）, `mindist_1/2/3`（最小原子間距離の行列、`atype` の順序に対応）。
  - `[ASE]`: `ase_python`（ASE計算スクリプトのファイル名。`calc_in/ase_in.py` が実行時に作業ディレクトリへコピーされる）。
  - `[option]`: 空（未使用）。
- `legacy/cryspy_.in`, `legacy/cryspy_EA.in`, `legacy/cryspy_PdCo.in`, `legacy/cryspy_RS.in` — (退役済み)過去の実行例のスナップショット(Pd-Cu-Co 系、Pd-Co 系、EA 版、RS 版)。どこからも参照されない。現行の雛形は `cryspy.in` のみ。

### 計算エンジン設定（`calc_in/`）

- `calc_in/ase_in.py` — ASE を使った構造最適化スクリプトのサンプル(EMT + BFGS、`log.tote` にエネルギー、`CONTCAR` に構造)。`cryspy.in` の `ase_python = ase_in.py` と `calc_in/job_cryspy` が参照する名前で、`run_cryspy.py` が作業ディレクトリへコピーする。旧名 `ase_in.py_1` は `legacy/calc_in/` に残してある。`anl-cryspy generate` は別にテンプレート `src/anl_cryspy/templates/ase_in.py_1` を使う。
- `calc_in/ase_in_CHGNet.py` — CHGNet（機械学習ポテンシャル）を計算エンジンとして使うバージョン。`atoms.calc` に `CHGNetCalculator` をセットするだけの内容で、`use_device='cuda'` がデフォルト（GPUが無い環境では `'cpu'` に変更が必要、とコメントに明記）。
- `calc_in/job_cryspy` — ASE計算を起動するジョブスクリプト。`python3 ase_in.py` を実行し、CrySPY が監視する `stat_job` の3行目を `done` に書き換える（CrySPYのジョブ管理プロトコル準拠）。

### ジョブ投入（PBS）

- `job_pbs.sh`(systemC, `i2cpu`)/ `job_slurm.sh`(systemB, Slurm `i8cpu`)/ `job.sh`(= `job_pbs.sh`)— スケジューラ別ジョブスクリプト。本体は共通(`templates/job_body.sh`)でヘッダだけ違う。`anl-cryspy jobscript --cluster systemB -o job.sh` で生成(生成物と一致をテストで検証)。run_cryspy.py 経路でも `.anl_cryspy_version.json` に版と `auto_update=skipped_batch_job` を記録する。以下は PBS 版の説明:
- `job.sh` — PBS（`#PBS -q i2cpu` 等）ジョブスクリプト。`~/DFT/Cryspy/src/run_cryspy.py` を `CRYSPY_BIN=~/DFT/Cryspy/.venv/bin/cryspy` で実行し、`CRYSPY_NUM_WORKERS` を `PBS_NCPUS` から自動設定する。宛先メールは生成時に `anl-cryspy jobscript --mail ADDR`(または環境変数 `ANL_CRYSPY_MAIL`)で指定でき、既定値は `src/anl_cryspy/jobscript.py` の `MAIL`。

### src/ レイアウト

- `src/main.py` — `anl-cryspy` を引数なしで起動したときの使い方表示。
- `src/run_cryspy.py` — 上述のバッチランナー本体。
- `src/cryspy_make_cifs.py` — 各結果ディレクトリの `data/init_POSCARS` を pymatgen でパースし、`<結果ディレクトリ>/input/` に CIF ファイル群を書き出す後処理スクリプト。
- `src/anl_cryspy/cli.py`, `src/anl_cryspy/__init__.py` — `anl-cryspy` CLI のラッパー。`cli.py` は `generate` / `update` / `jobscript` を振り分け、引数なしなら `src/main.py` を `runpy` 経由で実行する。`generate.py`、`jobscript.py`、`versioning.py` が各機能の実体。`__init__.py` は空。

## 使い方（具体例）

### Python版（推奨・並列実行可）

```bash
cd /Users/tatetsu/GitHub/DFT/Cryspy
uv sync
# input.json を編集して探索したい元素・原子数範囲を指定
uv run python src/run_cryspy.py            # input.json の num_workers を使用
uv run python src/run_cryspy.py -n 8       # ワーカー数を明示指定
CRYSPY_NUM_WORKERS=16 uv run python src/run_cryspy.py
```

実行後、`Fe1Si1Al2/` のような組成名ディレクトリに CrySPY の出力（`data/`, `cryspy.stat` など）が格納され、`makecif: true`（デフォルト）であれば CIF も自動生成される。CIF だけ後から作り直したい場合:

```bash
uv run python src/cryspy_make_cifs.py
```

### PBS クラスターでの実行

```bash
qsub job.sh
```

`job.sh` は `~/DFT/Cryspy/src/run_cryspy.py` と `~/DFT/Cryspy/.venv/bin/cryspy` を使う(上記「クラスタ」参照)。作業ディレクトリには `input.json`、`cryspy.in`、`calc_in/` 一式を置く。

## 既知の問題・注意点

- **CrySPY 本体は `csp-cryspy` として `.venv` に入る(2026-11-18 から依存に宣言)。** `uv sync` 前の環境や、`.venv` の無い単体コピー先では PATH 上の `cryspy` が必要。
- **旧資産は `legacy/` に退役済み**(`runCryspy.sh`、`input.dat`、`cryspy_*.in` 4 本、旧名 `ase_in.py_1`)。現行の経路は `src/run_cryspy.py` + `cryspy.in` + `calc_in/`。
- **CHGNet 連携時の `use_device='cuda'` がデフォルト。** GPUの無い環境（多くのログインノード等）では `calc_in/ase_in_CHGNet.py` 内のコメント通り `'cpu'` に変更しないとエラーになる。
- **EA のハング**は下記「打ち切り・ハング対策」を参照(natot<3 と n_pop<=t_size は RS へフォールバック、それ以外は deadline/stall-timeout で打ち切り)。
- **他パッケージからの依存は無い。** grep で確認した限り、`DFT/`・`Command/` 配下の他コードは `Cryspy` のモジュールを import しておらず、ディレクトリ命名規約上の言及（将来 `0_Cryspy/` へ統一予定）に留まる。

## 推奨される次のステップ

- DFT リポジトリ全体でディレクトリ命名規約の統一（`0_Cryspy/` への移行）が検討されている場合、このディレクトリ名の変更がクラスターデプロイ設定(`job.sh` の `~/DFT/Cryspy` パス)に影響しないか、移行時に確認する。

## anl-cryspy generate(構造探索バックエンド、DFTCommon の structsearch 契約)

`anl-pyxtal generate` と同じ契約(`DFTCommon/docs/STRUCTSEARCH_CONTRACT.md`、schema は `docs/schemas/structsearch_generate.schema.json`)で、
CrySPY(RS/EA)+ MLIP 緩和による探索を行い、**緩和後エネルギー上位 k(=`--n`)構造**を CIF で出力する。既存の `anl-cryspy`(引数なし)や
`run_cryspy.py`、`calc_in/` は変更していない。

```bash
anl-cryspy generate --composition Au2CuPd --n 5 --seed 0 --out OUT \
    --calculator chgnet-0.3 --algo ea --workers 2 --timeout 600 --json
```
- `--calculator`: `DFTCommon/calculators.yaml` のキー(既定 chgnet-0.3)。`emt` はテスト用ダブル。計算機の venv は
  catalog の `venv_python` に委譲(CrySPY 本体は Cryspy/.venv)。ase_in テンプレートは1枚(`src/anl_cryspy/templates/ase_in.py_1`)。
- `--algo rs|ea`(既定 ea)、`--tot-struc`(RS)、`--n-pop`/`--maxgen`(EA、maxgen は総世代数)、`--max-atoms`、`--timeout`(構造ごと秒)、`--workers`(上限2)。
- 出力 JSON の各構造に `energy_per_atom`(eV/atom)と `meta`(calculator, algo, cryspy_id, generation, opt_status)。重複は StructureMatcher で除去(重複CIFは出力しない)。
- 緩和は FrechetCellFilter + FixSymmetry + BFGS(fmax 0.05, 300 step)、スレッド<=4。システムメモリが 60% を超えたら中断(`ANL_CRYSPY_MEM_LIMIT`)。
- 作業ディレクトリは一時ディレクトリ(`ANL_CRYSPY_WORKROOT` で場所指定、`ANL_CRYSPY_KEEP=1` / `--workdir` で保持)。

限界: 組成は固定セル(`--max-atoms` 超なら gcd で縮約)。seed は cryspy.in の `[option] seed`(csp-cryspy>=1.5.0 の純正機能。1.5.x は `np.random.default_rng` を使うため、従来の sitecustomize 注入(random/numpy/PYTHONHASHSEED/pyxtal、残置)だけでは EA の再現が崩れた)で固定しており、
EMT では RS/EA とも再現を確認したが、ML 計算機の浮動小数点差で順位が変わる可能性がある(ベストエフォート)。
CrySPY は逐次起動方式のため小規模探索でも 1 起動あたり約 1.5 s の固定オーバーヘッドがある。
テスト: `uv run --offline --frozen --with pytest pytest -q`(`ANL_CRYSPY_TEST_SLOW=1` で EA/seed、`ANL_CRYSPY_TEST_CHGNET=1` で CHGNet も実行)。

### 活用可能な純正機能(csp-cryspy 1.4.3 で監査、1.5.1 の追加は末尾)
- console_scripts: `cryspy`(`-n` 非表示/`-c` clean/`-b` backup/`-g` debug/`-p` MPI。`cryspy.stat` が無ければ初期化、有れば再開)、
  `cryspy-skip ID...`(結果不正な構造を skip 扱いにし rslt/opt_struc/elite を更新)、`cryspy-calc-convex-hull GEN` と `cryspy-Eplot`(**algo=EA-vc 専用**の凸包計算/作図)。
- Python API: `cryspy.IO.pkl_data.load_rslt()`(DataFrame: E_eV_atom, Opt, Gen 等)/`load_opt_struc()`/`load_init_struc()`/`load_elite_*`。anl-cryspy generate は既にこれを使用。
- cryspy.in: `stop_next_struc`/`recalc`/`maxgen_ea`/`struc_mode`/`spgnum`/`n_elite` 等。乱数 seed のキーは 1.4.3 には無い(1.5.0 で `[option] seed` が追加)。
- 将来: 多元系の安定性評価は algo=EA-vc + `end_point` で純正凸包(`data/convex_hull`)が使える(現 generate は固定組成のため未使用)。
- 1.5.x の追加(公式 CHANGELOG。seed 以外は generate では未使用): `[option] seed`(純正の乱数 seed。generate は 1.5.1 対応で使用)、`[EA] max_parent_attempts`(既定 50。親選択の試行上限。下記 2 原子 EA ハングの緩和になり得るが未検証)、`rslt_out`/`energy_output_interval`/`backup_interval`、`[visual]` 節、`end_point`→`ref_energies` 改名(旧名も可)、`add_max`/`elim_max` 既定 3→5(EA-vc)、`cryspy-print`/`cryspy-extract-struc`。1.4.0 で `natot` キーは廃止(generate は書くが無視され、1.5.1 でも動作確認済み)。

### 再実行オプション(--resume / --force)
- 既定: out が空でないと `out_not_empty`(exit 1)。契約どおり。
- 実行時に `out/.anl_cryspy_manifest.json`(コマンド・組成・seed・workdir・生成CIF一覧)を書く。
- `--resume`: マニフェストと `--workdir`(要 `cryspy.stat`)から純正の再開(`cryspy -n`)で続行。完了済みなら再探索せず再出力。条件(組成/algo/seed/calculator)が違う、または workdir が無い場合は `resume_unavailable`(exit 1)。再開したい探索は最初から `--workdir` を指定すること。
- `--force`: マニフェスト記載のファイル(と、ユーザー指定 workdir 内の CrySPY 固定名の生成物)のみ削除して再実行。マニフェストが無ければ何も消さずエラー。無関係なファイルは残る。両者は排他。
- ラウンド間の引継ぎは未実装(契約外)。

### 打ち切り・ハング対策(--deadline / --stall-timeout / --ea-min-atoms)

| オプション | 既定 | 意味 |
|---|---|---|
| `--deadline SECONDS` | 1800 | generate 全体の壁時計の締切。`--timeout` は構造ごとの緩和の上限で、全体の締切ではない |
| `--stall-timeout SECONDS` | 600 | cryspy.stat / data/ / work/ の更新と log_cryspy の増加が止まって SECONDS 経ったら打ち切る。誤検出防止のため `max(値, --timeout+60)` に引き上げ(警告に記録) |
| `--ea-min-atoms N` | 3 | `--algo ea` で総原子数(既約化後)が N 未満、または `n_pop` が t_size(=2)以下なら RS にフォールバック。`0` で無効化 |

- 超過時は、**自分が `start_new_session=True` で起動した cryspy のプロセスグループだけ**を SIGTERM→(5秒)→SIGKILL で終了し、それまでに緩和済みの構造を返す。JSON に `truncated: true`, `truncated_reason: "deadline"|"stall"`, `warnings`(追加のみで後方互換)。構造が0なら `status: error`, `code: search_stalled`, exit 2。
- 打ち切り時 workdir は(一時でも)残し、manifest に `status: "truncated"`/`truncated_reason` を記録。`--workdir` 指定で実行していれば `--resume` で続行できる(`--force` との併用不可は従来どおり)。
- フォールバック時は `params.algo_effective: "rs"`, `params.algo_fallback: "ea->rs (natot<3)"`(n_pop が t_size 以下のときは `"ea->rs (n_pop<=2)"`)(通常は `algo_effective` のみ、`algo_fallback: null`)。

#### 既知の問題: EA が 2 原子相でハングする
原因(cryspy 1.4.3 のソースとログから確定的、実行中のスタックは未採取): `cryspy/EA/gen_struc_EA/select_parents.py::_tournament` は、交叉の 2 親目を「1 親目と異なる ID」になるまで `while` で再抽選する。世代1後の重複除去ランキングが `t_size`(=2)以下の本数(2 原子 AuCu で頻発)だと、`replace=False` の抽選が常に同じ上位 1 構造を選び、無限ループになる(ログは "Generate children" の mindist 出力で止まり、CPU を使い続け、進捗なし)。EMT/AuCu/n_pop=6/maxgen=3 で 4 回中 1 回再現(他 3 回完走)。cryspy 側の修正は行わず、(1) natot<3 の RS フォールバック、(2) deadline/stall-timeout で緩和する。natot>=3 でも重複除去後の候補が 2 以下なら理論上起こり得るため、事前判定は `n_pop<=t_size` も対象にした(`generate.ea_fallback_reason`)。natot>=3 かつ n_pop>2 で世代内の重複が極端に多い場合は事前には判定できず、deadline/stall-timeout が最終防衛線。実際のハングで打ち切りが発動したかは未確認(テストは模擬プロセスで検証)。
