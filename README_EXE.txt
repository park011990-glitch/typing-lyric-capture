# 가사 문장 인식기 - Windows EXE 만들기

이 패키지에는 프로그램 원본과 GitHub Actions 자동 빌드 설정이 포함되어 있습니다.
현재 제작 환경은 Windows가 아니어서 여기서 Windows 실행 파일(.exe)을 직접 컴파일할 수는 없습니다.

## Python 설치 없이 EXE 받기

1. GitHub에 로그인하고 새 비공개 저장소(repository)를 만듭니다.
2. 이 ZIP의 압축을 푼 뒤 파일 전체를 저장소에 업로드합니다.
   - `.github/workflows/build-windows.yml` 폴더도 반드시 포함해야 합니다.
3. 저장소의 **Actions** 탭을 엽니다.
4. 왼쪽에서 **Build Windows EXE**를 선택합니다.
5. **Run workflow**를 눌러 빌드를 시작합니다.
6. 빌드가 끝나면 실행 결과 페이지 아래 **Artifacts**에서
   `TypingLyricCapture-Windows`를 다운로드합니다.
7. 압축을 풀고 `TypingLyricCapture.exe`를 실행합니다.

이후 실행할 PC에는 Python을 설치할 필요가 없습니다.

## 첫 실행 참고
- OCR 한국어 모델은 EasyOCR이 첫 실행 시 다운로드할 수 있어 인터넷 연결이 필요할 수 있습니다.
- EXE 파일은 PyTorch/EasyOCR가 포함되어 크기가 매우 클 수 있습니다.
- Windows SmartScreen이 알 수 없는 게시자의 앱이라고 경고할 수 있습니다.
  직접 빌드한 파일인지 확인한 뒤 실행하세요.

## 프로그램 사용
1. EXE 실행
2. 크롬에서 게임 실행
3. `인식 영역 지정`으로 가사가 나타나는 부분을 드래그
4. `인식 시작`
5. 인식된 문장을 클릭해 클립보드로 복사

## 주의
화면 캡처는 Windows 그래픽/브라우저 설정에 따라 전체 화면 게임에서 검은 화면으로 잡힐 수 있습니다.
그 경우 크롬 창 모드로 테스트하거나 하드웨어 가속 설정을 조정해야 할 수 있습니다.
OCR은 글꼴, 움직임, 배경 효과에 따라 문장을 잘못 읽거나 놓칠 수 있습니다.
