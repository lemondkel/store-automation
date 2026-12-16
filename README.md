# store-automation

lemondkel 앱의 스토어 제출 공통 설정이다. 에이전트는 새 모바일 앱을 올리기 전에 `SKILL.md` 를 따른다.

개인정보처리방침은 GitHub Pages에 올린다.

```bash
bash publish-privacy.sh <slug> <directory-with-index-and-privacy>
```

Apple 번들 ID 등록:

```bash
python3 scripts/asc_app.py \
  --name "스토어 이름" \
  --bundle-id com.lemonfree.slug \
  --bundle-name Slug \
  --sku slug \
  --privacy-url https://lemondkel.github.io/slug-policy/
```

Apple 키와 Play 서비스 계정 JSON은 저장소에 없다. `~/.config/store-automation/` 에만 둔다. 식별자와 권한 범위는 `SKILL.md` 에 있다.
