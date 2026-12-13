# Roadmap

Grok for Builders 신청과 함께 공개 개발 중입니다.

## Done
- 논문/연구 노트 -> 고정 JSON 요약 (problem, method, contributions, datasets, results, limitations, keywords, confidence)
- Grok API 호출 + 스키마 검증, 오프라인 휴리스틱 폴백
- 조사 질문 계획, 출처 중복 제거/정렬, 인용 문장 확인 모듈 추가

## Next
- [ ] Grok으로 조사 질문 확장
- [ ] 검색 결과 수집과 출처 신뢰도 표시
- [ ] 인용 검증을 문장 단위 대조로 강화
- [ ] 한국어 리포트 내보내기 (티스토리 스터디 글 초안)
- [ ] 평가셋으로 요약 품질 측정
- [ ] PDF/HTML 입력 지원 검토

## Principles
- 없는 출처, 없는 수치를 지어내지 않습니다.
- API 키와 비밀번호는 저장소에 올리지 않습니다. 환경변수로만 받습니다.
- 오프라인 모드 결과는 오프라인이라고 표시합니다.
