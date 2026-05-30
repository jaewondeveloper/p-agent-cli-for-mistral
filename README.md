# p-agent for Mistral

By **jaewondeveloper** 

Mistral AI 기반 로컬 파일 에이전트 CLI입니다. Gemini CLI처럼 CMD에서 바로 실행하고, 터미널 UI로 API 키를 입력합니다.

GitHub: https://github.com/jaewondeveloper/p-agent-cli-for-mistral

## 기본 모델

무료 Experiment 플랜에서 **월 토큰 한도(10억)** 를 가장 오래 쓰도록 `ministral-8b-latest` 를 기본값으로 사용합니다.

- 131K 컨텍스트, function calling 지원
- Large 대비 토큰 소비가 적어 같은 한도로 더 많이 사용 가능

다른 모델을 쓰려면:

```cmd
set P_AGENT_MODEL=mistral-large-latest
p-agent-mistralcli
```

또는 `--model mistral-large-latest`

## 전역 설치 (CMD에서 바로 실행)

프로젝트 폴더에서 `install.cmd`를 실행하면 한국어 안내와 함께 자동 설치됩니다.

설치 후 **어느 폴더에서든**:

```cmd
p-agent-mistralcli
```

처음 실행하면 배너와 함께 API 키 입력 화면이 뜹니다. 저장하면 다음부터는 자동으로 불러옵니다.

> 명령을 찾을 수 없으면 `install.cmd`를 다시 실행하세요.  
> `%APPDATA%\Python\Python312\Scripts`가 사용자 PATH에 자동 추가됩니다.

## 개발용 설치

```cmd
git clone https://github.com/jaewondeveloper/p-agent-cli-for-mistral.git
cd p-agent-cli-for-mistral
python -m venv .venv
.venv\Scripts\pip install -e .
.venv\Scripts\p-agent-mistralcli
```

## 사용법

```cmd
REM 대화형 UI (기본)
p-agent-mistralcli

REM API 키를 옵션으로
p-agent-mistralcli --api-key YOUR_MISTRAL_API_KEY

REM 환경 변수 (입력 UI 건너뜀)
set MISTRAL_API_KEY=YOUR_KEY
p-agent-mistralcli

REM 작업 폴더 지정
p-agent-mistralcli -w C:\path\to\project

REM 한 번만 실행
p-agent-mistralcli run "README.md에 설치 방법을 추가해줘"
```

## 세션 명령

| 명령 | 설명 |
|------|------|
| `/help` | 도움말 |
| `/auth` | API 키 다시 입력 |
| `/exit`, `/quit` | 종료 |
| `/clear` | 화면 초기화 |

## API 키 저장 위치

`%USERPROFILE%\.p-agent-mistral\credentials.json`

## API 키 발급

[Mistral AI Console](https://console.mistral.ai/)

## License

MIT
