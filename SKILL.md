---
name: store-automation
description: lemondkel 앱의 App Store, Google Play 제출, 개인정보처리방침 GitHub Pages 게시. 새 모바일 앱을 스토어에 올릴 때 사용한다.
---

# 스토어 자동화

개발자 콘솔 계정은 `gkwkdlawoa` 이다. `gkwkdlawoh` 에는 앱, API 키, Cloud 프로젝트를 만들지 않는다.

비밀 파일의 내용은 채팅, git, 로그에 남기지 않는다. 경로와 공개 식별자만 적는다.

## 비밀 파일

둘 다 `chmod 600` 으로 `~/.config/store-automation/` 에 둔다.

- Apple 키: `~/.config/store-automation/AuthKey_2DY7HLKLA7.p8`
  - Key ID `2DY7HLKLA7`
  - Issuer ID `de53aed9-b8f2-4e2b-86d0-6655030e9182`
- Play 서비스 계정: `~/.config/store-automation/play-service-account.json`
  - 이메일 `daseot-play@worker-220ba.iam.gserviceaccount.com`
  - Play 개발자 계정 `8191894438511264958` 에 계정 전체 출시 권한이 있다

앱 저장소에서는 두 파일을 `mobile/secrets/` 로 복사한다. `secrets/` 와 `*.p8` 는 gitignore 되어 있어야 한다. `eas.json` 은 그 상대 경로를 가리킨다.

```json
"ios": {
  "ascApiKeyPath": "./secrets/AuthKey_2DY7HLKLA7.p8",
  "ascApiKeyIssuerId": "de53aed9-b8f2-4e2b-86d0-6655030e9182",
  "ascApiKeyId": "2DY7HLKLA7"
},
"android": {
  "serviceAccountKeyPath": "./secrets/play-service-account.json",
  "track": "production",
  "releaseStatus": "draft"
}
```

Expo 계정은 `lemondkel` 이다. 번들 ID 기본값은 `com.lemonfree.<slug>` 이다.

## 개인정보처리방침

`index.html` 과 `privacy.html` 이 있는 디렉터리에서:

```bash
bash publish-privacy.sh <slug> <directory>
```

공개 주소는 `https://lemondkel.github.io/<slug>-policy/` 이다. App Store와 Play 모두 이 주소를 쓴다.

## Apple

```bash
python3 scripts/asc_app.py \
  --name "스토어 이름" \
  --bundle-id com.lemonfree.slug \
  --bundle-name Slug \
  --sku slug \
  --privacy-url https://lemondkel.github.io/slug-policy/
```

`--bundle-name` 은 영문이어야 한다. 스토어 이름은 한글이어도 된다.

이 키로 되는 일: 번들 ID 등록, 기존 앱 조회, 개인정보처리방침 URL 수정, EAS 제출.

이 키로 안 되는 일: App Store Connect 앱 레코드 생성. API가 `403 app_create_forbidden` 을 반환한다. Admin 역할 키가 생기기 전에는 앱 레코드만 App Store Connect에서 한 번 만든다. 번들 ID는 그 전에 스크립트가 등록한다.

## Play

Play에는 앱 레코드를 만드는 API가 없다. 콘솔에서 앱을 만든 뒤 `eas submit` 이 서비스 계정으로 AAB를 올린다. 프로덕션 권한이 잠긴 개인 계정이면 트랙을 `closed` 로 두고, 테스터 12명이 14일 연속 참여한 뒤에 프로덕션을 신청한다. 이미 프로덕션 권한이 열린 계정이면 `production` 초안으로 올린다.

## 제출

```bash
npx eas-cli build --platform all --profile production
npx eas-cli submit --platform all --profile production --latest
```

스크린샷, 연령 등급, 데이터 보안, Play 앱 콘텐츠 선언은 각 스토어 양식이다. 빌드와 비밀 키 연결을 그 양식과 섞지 않는다.
