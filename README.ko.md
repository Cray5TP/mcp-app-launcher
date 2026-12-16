<p align="center"><img src="assets/hero.ko.png" alt="MCP 앱이 준비될 때까지 sleep 15를 쓰지 않아요. 준비 감지 58 ms, 실측." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-338ced?style=flat-square" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/tests-9_passing-00a888?style=flat-square" alt="9 tests passing">
  <img src="https://img.shields.io/badge/dependencies-none-d28e05?style=flat-square" alt="no dependencies">
</p>

<h1 align="center">⏱️ 포트가 열리고 58 ms 뒤에 MCP 앱이 준비된 걸 알아차려요.<br><code>sleep 15</code>는 이제 그만.</h1>

<h3 align="center">GUI 앱(MCP 애드온을 단 Blender, Rive, 포트가 있는 아무 앱)을 최소화로 띄우고, 포트가 열릴 때까지 기다리고, 이미 열려 있으면 그대로 쓰고, 자기가 띄운 것만 닫는 작은 파이썬 파일이에요.<br>Windows 11에서 가짜 앱과 진짜 Blender 5.3.0으로 쟀어요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>⏱️ 58 ms</h2><b>포트가 열린 뒤 감지까지</b><br><sub>14번 시작의 중앙값, 가짜 앱(SIMULATED)</sub></td>
<td align="center" width="33%"><h2>♻️ 1 ms</h2><b>이미 열린 앱을 재사용할 때</b><br><sub>별도 명령으로는 263 ms, 대부분 파이썬 시작 시간</sub></td>
<td align="center" width="33%"><h2>🪟 8.4 s</h2><b>진짜 Blender 5.3.0 창이 준비되기까지</b><br><sub>5번, 7.2~10.3초, 5/5 최소화·정상 종료</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-동작-방식">⚙️ 동작 방식</a> · <a href="#%EF%B8%8F-한계">⚠️ 한계</a> · <a href="README.md">🇺🇸 English</a></p>

<p align="center"><img src="assets/results.ko.png" alt="진짜 Blender 5.3.0 창 5번의 준비 시간, 가짜 앱, 재사용 시간" width="100%"></p>

> [!TIP]
> **에이전트가 MCP로 Blender 같은 GUI 앱과 대화하게 하고 있나요?** 첫 요청 전에 `start`, 마지막 요청 뒤에 `stop`을 부르면 돼요. 이미 앱을 열어 뒀다면 `start`가 열린 포트를 보고 창을 건드리지 않아요.

## 🙋 처음이라면

일부 AI 도우미는 MCP라는 "다리"로 데스크톱 프로그램(예: 3D 프로그램 Blender)을 조종할 수 있어요. 하지만 그 프로그램의 창이 열려서 준비가 끝난 동안에만 가능해요. 스크립트가 프로그램을 켜고 무조건 15초를 기다리면 너무 오래 기다리거나 너무 일찍 시도하게 돼요. `mcp-app-launcher`는 프로그램을 최소화해서 켜고, 정말 준비될 때까지 계속 확인한 뒤 스크립트에 알려 줘요. 이미 직접 열어 둔 프로그램은 건드리지 않고, 자기가 켠 것만 닫아요. 데스크톱 앱에 AI 에이전트나 스크립트를 연결해 쓰는 사람에게 맞아요. 대표 숫자 "58 ms"는 프로그램이 준비된 뒤 약 20분의 1초 안에 런처가 알아챈다는 뜻이에요. 기다리는 시간이 낭비되지 않아요.

### 📖 용어 풀이

- **MCP(Model Context Protocol)**: AI 도우미가 다른 프로그램과 대화하고 그 기능을 쓰게 해 주는 표준 방식이에요.
- **GUI 앱**: 창과 버튼이 있는 보통 프로그램이에요. 글자 명령만 쓰는 프로그램과 달라요.
- **포트(port)**: 컴퓨터에 있는 번호 붙은 "문"이에요. 프로그램이 메시지 받을 준비가 되면 이 문을 열어요. 문이 열리면 준비된 거예요.
- **TCP 연결**: 컴퓨터 안에서 두 프로그램이 포트로 대화하는 보통 방식이에요. 연결이 받아들여지면 문이 열린 거예요.
- **폴링(polling)**: "아직 준비됐나요?" 하고 짧은 간격으로 계속 확인하는 거예요.
- **sleep 15**: 아무것도 확인하지 않고 15초를 그냥 기다리라는 스크립트 줄이에요.
- **최소화 / 포커스**: 최소화는 창을 작업 표시줄로 내리는 거예요. 포커스는 지금 입력하고 있는 창인데, 런처는 이걸 빼앗지 않아요.
- **애드온(add-on)**: 프로그램 안에 설치하는 추가 기능이에요. Blender MCP 애드온이 AI가 Blender와 대화하게 해 줘요.
- **백그라운드 모드**: 창 없이 Blender를 실행하는 거예요.
- **pid(프로세스 번호)**: 실행 중인 프로그램마다 윈도우가 붙이는 번호예요. 이 번호로 찾아서 닫아요.
- **종료 코드**: 명령이 끝날 때 돌려주는 작은 숫자예요. 0은 성공, 1은 실패예요.
- **설정 파일 / TOML / JSON**: 글자로 된 설정 파일이에요. TOML과 JSON은 이를 적는 두 방식이에요.
- **환경 변수(`${ENV_VAR}`)**: 시스템에 저장된 이름 붙은 설정이에요. 파일 경로를 설정 파일에 직접 적지 않으려고 써요.
- **중앙값 / n**: 여러 번 실행한 값의 가운데 값, 그리고 실행 횟수예요.
- **지연(latency, lag)**: 일이 일어난 때부터 도구가 알아챌 때까지의 기다림이에요.
- **시뮬레이션 앱 / 대역**: 시간 측정용으로 진짜처럼 움직이게 만든 작은 가짜 프로그램이에요.
- **SIGTERM / SIGKILL / taskkill**: 프로그램을 닫는 방법이에요. 먼저 정중하게 부탁하고, 말을 안 들으면 강제로 닫아요.
- **shim**: 진짜 프로그램을 켜 주고 바로 끝나는 아주 작은 실행기예요.
- **스플래시 창**: 어떤 프로그램이 시작할 때 잠깐 보여 주는 작은 그림 창이에요.

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="Before and after" width="100%"></p>

왼쪽은 고정 sleep으로 짐작하는 스크립트, 오른쪽은 같은 모의 앱(포트가 2초 뒤에 열림)에 런처의 start·status·stop을 실제로 돌린 출력이에요. `python analysis/before_after.py`로 다시 만들 수 있어요.

## 🤔 왜 필요해요

GUI 앱의 MCP 다리는 앱 창이 떠 있어야 동작해요. 예를 들어 Blender MCP 애드온은 백그라운드 모드에서는 서버를 안 열어요. 앱을 하루 종일 켜 두면 메모리가 아깝고, `start app; sleep 15`는 너무 느리거나 모자라요. 이 PC에서 Blender 첫 시작은 7~10초로 매번 달랐어요. 이 도구는 포커스를 뺏지 않고 최소화로 띄운 뒤 50 ms마다 포트를 확인해서, 준비되면 바로 알려 줘요.

| 명령 | 하는 일 |
|---|---|
| `start APP [--port N]` | 포트가 이미 열려 있으면 그대로 쓰고 아무것도 안 띄워요. 아니면 실행, 최소화, 포트 대기 후 준비되면 종료 코드 0. 포트가 안 열리거나 앱이 먼저 끝나면 앱을 닫고 1을 돌려줘요 |
| `stop APP\|all` | 이 도구가 띄운 앱만 닫아요(먼저 정중히, `stop_grace`초 뒤 강제). 직접 연 앱은 건드리지 않아요 |
| `status` | 포트 열림/닫힘, 이 도구가 띄웠는지, pid |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="status, start, 다시 start(재사용), status, stop, status 실제 출력" width="88%"></p>

의존성이 없고 파이썬 3.11 이상이면 돼요(TOML 해석이 표준 라이브러리에 있어요).

```sh
git clone https://github.com/Cray5TP/mcp-app-launcher
cd mcp-app-launcher
cp mcp-apps.example.toml mcp-apps.toml    # 앱의 exe / port를 고쳐요
python mcp_app_launcher.py start blender  # 또는 pip install . 후 mcp-app-launcher start blender
python mcp_app_launcher.py stop blender
```

설정 파일은 `--config 파일`, `$MCP_APP_LAUNCHER_CONFIG`, `./mcp-apps.toml` 순서로 찾아요(JSON도 돼요). 경로는 코드에 박지 않고 `exe`·`args`에 `${환경변수}`를 쓰고, `{port}`는 포트로 바뀌어요.

```toml
[apps.blender]
exe = "${BLENDER_EXE}"
args = ["--no-window-focus", "--python-expr", "import bpy; bpy.context.scene.blendermcp_port = {port}"]
port = 9876
ready_timeout = 120   # 초. 그 밖에 settle = 1.0, minimize = true, stop_grace = 8.0
```

어떤 pid를 이 도구가 띄웠는지는 `$MCP_APP_LAUNCHER_STATE` 또는 `~/.mcp-app-launcher/state.json`에 저장해요.

## 📊 결과

Windows 11, Python 3.12.8, 논리 CPU 32개, 2026-12-14. 재현: `python analysis/bench.py --blender blender.exe경로` (원본 수치는 `analysis/results.json`).

- **감지 지연 중앙값 58 ms (22~239 ms, n = 14).** 가짜 앱(`tests/fake_app.py`)이 1.5초 또는 4.0초 뒤에 포트를 열며 시각을 기록하고, 런처가 돌아온 시각과 비교했어요. **앱은 SIMULATED**, 런처는 진짜예요. 실행마다 달라서(같은 스크립트의 앞선 실행에서는 1.5초 앱의 중앙값이 218 ms) "수십~수백 ms"로 읽어 주세요.
- **재사용 1.0 ms(같은 프로세스), 263 ms(별도 명령).** 포트가 이미 열린 상태에서 100번, 그리고 `python mcp_app_launcher.py start`를 10번 따로 실행했어요.
- **진짜 Blender 5.3.0 창 모드 중앙값 8.4초, 5번: 7.2, 7.5, 8.4, 8.5, 10.3초**(1초 `settle` 포함). 런처가 창을 띄워 최소화했고, 준비된 뒤 그 프로세스의 보이는 창이 최소화 안 된 채 남은 경우는 없었고, `stop` 뒤 프로세스와 포트가 5/5 사라졌어요. **쓰지 않은 것:** MCP 애드온. Blender의 `--python-expr`로 띄운 작은 소켓 서버가 애드온 대신이라서, Blender 시작+최소화+포트 감지를 잰 것이고 애드온 자체의 시작 시간은 아니에요.
- **진짜 Blender 5.3.0 백그라운드 모드(`-b`) 중앙값 1.3초**: 프로세스 시작부터 파이썬 스크립트가 첫 줄을 찍을 때까지(5번). 창도 애드온도 없어요. 창 모드가 얼마나 더 드는지 보여 주려고 넣었어요.
- **고정 sleep과 비교:** 맹목적인 sleep은 가장 느린 시작(여기서는 10.3초)을 덮어야 해서 11초 이상이어야 해요. 런처는 7.2~10.3초에 돌아왔어요. 이 PC에서는 이득이 크지 않고, 더 큰 이득은 추측보다 시작이 느릴 때 실패하지 않는 점이에요.

**숫자 읽는 법.** 감지 지연은 낮을수록 좋아요. 몇 초 걸리는 앱 옆에서 몇백 ms 아래는 눈에 띄지 않아요. 재사용 시간은 0에 가까워야 해요(1 ms). 새로 켤 게 없기 때문이에요. Blender가 준비되기까지의 시간은 대부분 Blender 자체의 시작 시간이라서 7.2~10.3초처럼 퍼지는 게 정상이에요. 중요한 건 런처가 짐작이 아니라 실제 시간을 따라간다는 거예요. "5/5 최소화되고 깔끔하게 닫힘"이 좋은 결과예요. 숫자가 낮으면 창이나 프로세스가 남았다는 뜻이에요.

## ⚙️ 동작 방식

1. `start`: 포트가 TCP 연결을 받으면 "reusing"을 찍고 돌아와요. 상태 파일은 건드리지 않아요.
2. 아니면 `exe`와 `args`로 실행해요. 런처가 껍데기뿐이면(Windows `explorer.exe shell:AppsFolder\...`) `pid_image = "App.exe"`를 적어, 그 이미지 이름의 새 프로세스를 추적해요.
3. 50 ms마다: 앱 창을 최소화하고(Windows: pid의 보이는 최상위 창마다 `ShowWindow(SW_SHOWMINNOACTIVE)`, 포커스를 뺏지 않아요), 포트를 확인하고, 프로세스가 죽었으면 일찍 멈춰요. 포트가 열린 뒤 `settle`초 기다렸다가 한 번 더 최소화해서 늦게 뜨는 스플래시 창까지 잡아요.
4. `stop`: Windows는 `taskkill /T`(정중히), `stop_grace`초 뒤 `/F`. 닫을 창이 없는 앱은 바로 강제 종료해요. macOS/Linux는 프로세스 그룹에 SIGTERM 후 SIGKILL. 포트가 닫힐 때까지 기다려요.

**Windows 전용:** 최소화, `pid_image`. macOS·Linux에서는 나머지는 되지만 최소화는 아무 일도 안 해서 창이 그대로 보여요.

## ⚠️ 한계

- Windows 11에서만 시험했어요. macOS/Linux 경로(프로세스 그룹, 시그널)는 돌려 보지 못했어요.
- Blender 시간은 진짜 MCP 애드온이 아니라 대역 소켓 서버로 쟀어요. 예시 설정의 `blendermcp_port`는 어느 인기 애드온의 속성이니, 쓰는 애드온의 설정을 확인하세요.
- `pid_image`는 가짜 런처로 시험했고, 진짜 Windows 스토어 앱(Rive)으로는 안 해 봤어요.
- "준비됨"은 "TCP 포트가 연결을 받는다"는 뜻이지 "MCP 서버가 응답한다"가 아니에요. 서버가 준비되기 전에 포트부터 여는 애드온은 일찍 준비됨으로 나와요.
- 최소화는 타이머로 확인해서, 첫 확인 전에 잠깐 보이는 창은 깜빡일 수 있어요.
- 숫자는 한 PC, 적은 횟수(Blender 5번)에서 나왔고 흔들려요. 원본 JSON을 보세요.

## ⭐ 도움이 됐다면

별을 눌러 주면 다른 사람이 찾기 쉬워요. 📮 다른 앱의 설정 블록을 이슈로 보내 주셔도 좋아요.

## 📄 라이선스

MIT, [LICENSE](LICENSE) 참고.
