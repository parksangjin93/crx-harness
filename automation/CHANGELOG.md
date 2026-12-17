# 자동 회귀 루프 변경 이력

## Cycle 0 (준비, 2026-09-23 11:17)
사용자 요청: 추석 연휴(~9/28) 동안 6시간마다 자동 실행 + 분석 + 수정. 전부 자동 적용 승인, 무인 랙 운용 승인.

- 백업: `automation/backups/pre_cycle1_20260923_111717/spec_v2.xlsx`
- 적용한 수정 (직전 세션에서 조사한 TC032/TC033 후속):
  - **TC033**: CHECK VALUE `(bsd) ====== BSD Status for` → `BSD statistics.. ch`
    - 근거: 최신 런 uart.log(112k~118k줄, ACC_CYCLE 여러 회) 전수 검색 결과 과거 VALUE는 0건. 현재 FW(8e06dd_260921)는 `(dvr_app) BSD statistics.. chN total N, N.Nfps` 형태로 출력. 과거 "42만건 확인"은 다른(구) FW 빌드 기준으로 보임.
  - **TC032**: BLOCKED_BY 설정 (`FW 로그에 ADAS 주기 통계 로그 없음 - 스펙 재검토 필요`)
    - 근거: `(ADAS) ADAS statistics.. total` 패턴이 uart.log 전체에서 0건. ADAS 자체는 정상 init 성공(`dta_adas_initialize(0) succeed!!!`)하지만 DSM/BSD와 달리 이 FW는 ADAS의 주기 통계 로그를 아예 안 찍는 것으로 보임 — TIMEOUT 문제가 아니라 대체 지표가 없는 상태라 무기한 재시도해도 계속 실패했을 것. FW팀 확인 전까지 blocked.
- `harness.spec.load()`로 재로드 검증 완료 (TC032 blocked_by 설정됨, TC033 신규 VALUE 정상 반영).

## Cycle 1 (2026-09-23 11:19:15 ~ 12:40:00, 분석 12:42)
결과: crx3212 31P/6F/4S, trx3208 32P/6F/4S/1장비오류, vmc8pro 29P/8F/4S, xvm508 31P/7F/5S(blocked 1개 늘어남=TC032 확인).

이미 알려진 실패 (재조사 안 함): TC021/22/23/25(네트워크), TC030(RTC, 4대 전부), TC014/TC041(잔여 랜덤 미검출 baseline), TC034/TC039/TC012(BOOT 패턴 간헐적 미검출 - 기존 known-issue 카테고리), TC037(SHUTDOWN 패턴 간헐적 미검출 - 동일 카테고리).

**신규 발견 및 수정: TC123 "장비오류" (trx3208)**
- 증상: TC123(SOFT_CYCLE 액션)이 killall 후 `(LogWriter) SHUTDOWN` 로그를 90초 내 못 받아 `InfraError`로 하드 실패(장비오류) — TC 실패가 아니라 harness가 그 자리에서 죽는 수준.
- 원인: `harness/dut.py`의 `soft_cycle()`이 SHUTDOWN 로그 미검출 시 곧바로 InfraError를 던지는 구조였음. 이 세션 초반에 `acc_cycle()`에 적용했던 "SHUTDOWN/POWER-DOWN 로그 한 줄이 CP2108 공유로 간헐적으로 누락될 수 있으니 다음 로그로 교차 확인 후 관용 처리"하는 패턴이 `soft_cycle()`에는 없었음.
- 조치: `soft_cycle()`에 동일한 교차 확인 로직 추가 — SHUTDOWN 패턴이 안 걸리면 즉시 실패시키지 않고 다음 로그(`dvr_app is terminated`)로 실제 종료 여부를 재확인, 그것마저 없을 때만 InfraError. 백업: `automation/backups/cycle1_20260923_124219/dut.py`. `python -c "import harness.dut"`로 문법 검증 완료 (실제 장비 재현 검증은 다음 사이클 결과로 확인 예정).
- 참고: XVM508 쪽 TC037도 같은 카테고리(SHUTDOWN 패턴 미검출)지만 그쪽은 일반 CHECK 스텝 실패(장비오류 아님)라서 이번 수정과 무관 — 구조적으로 다른 코드 경로.

다음 사이클(cycle 2) 시작 예정: ~17:19 (6시간 주기).

## Cycle 2 (2026-09-23 17:20:32 ~ 18:42:33, 분석 직후)
결과: crx3212 32P/5F/4S, vmc8pro 31P/6F/4S, trx3208 36P/3F/4S(장비오류 없음!), xvm508 32P/6F/5S.

전부 이미 알려진 실패: TC021/22/23/25(네트워크), TC030(RTC, 4대 전부), TC015(vmc/xvm, 잔여 랜덤 미검출 baseline — 원래 %표에도 있던 항목).

**cycle 1에서 고친 `soft_cycle()` 교차 확인 패치 검증됨**: TC123이 이번엔 정상 통과, trx3208에 "장비오류" 자체가 안 나타남. 1회 관측이라 완전 확정은 아니지만 좋은 신호.

신규 버그 없음 — 이번 사이클은 수정 사항 없이 종료. 다음 사이클(cycle 3) 시작 예정: ~23:20.

## Cycle 3 (2026-09-23 23:21 ~ 2026-09-24 00:42, 분석 직후)
결과: crx3212 31P/6F/4S, trx3208 32P/6F/4S/1장비오류, vmc8pro 31P/6F/4S, xvm508 35P/3F/5S.

이미 알려진 실패: TC015(잔여 랜덤 baseline, crx), TC021/22/23/25(네트워크), TC030(RTC 4대), TC041(잔여 랜덤 baseline, trx), TC011 BOOT 미검출(vmc, 일반 CHECK 실패 - 장비오류 아님, known BOOT 미검출 카테고리), TC006 SHUTDOWN 미검출(xvm, 일반 CHECK 실패 - known SHUTDOWN 미검출 카테고리).

**신규는 아니지만 재발: TC011 "장비오류" (trx3208)**
- cycle 1에서 고친 `soft_cycle()`의 1차 교차 확인(SHUTDOWN → dvr_app is terminated)이 이번엔 **둘 다** 미검출로 다시 InfraError까지 갔음 (trace 확인: WARN 로그 두 번 다 찍히고 최종 InfraError).
- 1차 패치는 "한 줄 손실"만 커버했는데, 이번 사례는 두 로그가 동시에 안 잡힌 케이스라 부족했음.
- **추가 조치**: `soft_cycle()`에 최종 단계(재부팅 완료 BOOT 로그 + 로그인 성공) 확인을 한 겹 더 추가 — SHUTDOWN/terminated 로그가 둘 다 없어도, 실제로 재부팅+로그인까지 성공하면 정상 처리(로그 손실 vs 진짜 미종료를 최종적으로 재부팅 성공 여부로 가름). 진짜로 재부팅도 안 되면 그때 InfraError.
- 백업: `automation/backups/cycle3_20260924_004407/dut.py`. import 검증 완료. 다음 몇 사이클 결과로 재발 여부 계속 관찰 필요 — 완전히 안 없어질 수도 있음(근본 원인은 여전히 CP2108 공유 하드웨어 추정, 소프트웨어로는 관용 처리가 한계).

다음 사이클(cycle 4) 시작 예정: ~05:21.

## Cycle 4 (2026-09-24 05:22 ~ 06:44, 분석 직후) — ⚠️ 실제 FW 버그(커널 패닉) 발견, 코드 수정 없음
결과: crx3212 34P/3F/4S(개선), vmc8pro 31P/6F/4S, trx3208 33P/4F/4S/**2장비오류**, xvm508 31P/7F/5S.

**⚠️ trx3208에서 진짜 커널 패닉 발생 — 하니스 버그 아님, FW 버그로 추정. 코드 수정하지 않음.**
- TC003(DRV_Shutdown_Log) SOFT_CYCLE 도중, 그 다음 TC019 teardown에서 `forbidden` 패턴 검출기가 아래 4건을 실제로 잡음:
  ```
  [커널 메모리 접근 오류] Unable to handle kernel paging request
  [커널 스택 트레이스] Call trace:
  [커널 패닉]           Kernel panic - not syncing: Fatal exception
  [재부팅 실패 후 halt]  Reboot failed -- System halted
  ```
- 즉 dvr_app kill 직후 정상 재부팅 흐름 중간에 커널이 실제로 패닉→halt 됐고, 그 여파로 TC003·TC019 둘 다 soft_cycle()의 최종 재부팅 확인(cycle 3에서 추가한 fallback)까지 실패해서 장비오류(InfraError) 처리됨. cycle 3에서 추가한 "재부팅 완료로 최종 확인" 로직은 정상 동작한 것 — 로그 손실이 아니라 진짜 크래시였기 때문에 결국 InfraError로 올바르게 떨어짐(forbidden 검출기도 별도로 정확히 잡음, 서로 상충 없음).
- TC028(같은 run, trx3208)의 "SYSTEM_DRID 180s 미검출"은 이 크래시 여파로 재부팅이 평소보다 느려진 것으로 추정(같은 run 안에서 ACC_CYCLE로 실제 전원 재인가되면서 결국 복구됨 — TC030까지는 정상 도달).
- **이건 소프트웨어(하니스)로 "고칠" 문제가 아니라서 코드/스펙 변경 안 함.** 세션 전체에서 forbidden 패턴이 실제로 걸린 첫 사례로 보임 — 1회성 우발적 크래시인지 재현되는 FW 결함인지는 추가 관찰 필요. **연휴 끝나면 사람이 꼭 확인할 것: trx3208 FW(8e06dd_260921) 커널 패닉 건, Jira 티켓화 검토.**
- TC020(xvm508, 파일 close 180s 미검출)은 trx3208과 무관한 다른 보드 - 기존 잔여 랜덤 미검출 카테고리로 분류.

다음 사이클(cycle 5) 시작 예정: ~11:22. trx3208에서 같은 커널 패닉이 다시 나오는지 계속 지켜볼 것.

## Cycle 5 (2026-09-24 11:23 ~ 12:55, 분석 직후) — 코드 수정 없음, 관찰 결과만 기록
결과: crx3212 29P/7F/4S/**1장비오류**, trx3208 33P/5F/4S/**1장비오류**, vmc8pro 30P/7F/4S, xvm508 34P/4F/5S.

이미 알려진 실패: TC006(baseline), TC021/22/23/25(네트워크), TC030(RTC), TC041(baseline), TC013(baseline, xvm), TC028(post-ACC_CYCLE 로그 지연, 기존 카테고리), TC039(disk probe, 원래도 ~64% 대였던 TC — 신규 아님).

**⚠️ 장비오류 2건, 둘 다 코드 결함 아님으로 판단 — 수정 안 함:**
1. **crx3212 TC019**: `soft_cycle()`의 `_app_running()` 체크는 통과했는데, 바로 다음 `self.shell("killall -TERM dvr_app")` 명령이 30초간 응답 없음으로 InfraError. **캡처된 마지막 수신 로그가 커널 초기 SATA 드라이버 초기화 메시지(T+1.8~2.0s)** — 즉 명령을 보낸 시점에 장비가 이미 다시 부팅 중이었다는 뜻. TC018(ACC_CYCLE) 직후 TC019(SOFT_CYCLE)인데, `_app_running()`이 앱 동작을 확인한 바로 그 직후에 장비가 스스로 재부팅을 시작한 것으로 보임(우리 자극과 무관한 재부팅).
2. **trx3208 TC013**: SHUTDOWN/terminated/재부팅 완료(BOOT) 셋 다 시간 내 미검출 → InfraError. 이번엔 forbidden 패턴(커널 패닉 등)은 안 걸림 — 로그 손실인지 실제 무응답인지 구분 불가.

**중요 패턴**: **TC019이 벌써 두 사이클 연속 장비오류를 냄** (cycle 4: trx3208에서 실제 커널 패닉과 함께, cycle 5: crx3212에서 이번 증상). TC019 자체(SOFT_CYCLE, DRV_File_Close_RecInt)나 그 직전 TC018(ACC_CYCLE)과의 전환 구간에 뭔가 구조적으로 취약한 지점이 있을 가능성. 이건 하니스 코드의 "로그 손실 관용 처리" 문제가 아니라 **장비/FW가 우리 자극과 무관하게 예상치 못한 시점에 재부팅되는 현상**으로 보여서, 더 이상 소프트웨어 관용 로직을 추가하지 않기로 함(진짜 불안정을 감추는 꼴이 되기 때문). **연휴 끝나면 사람이 TC018→019 전환 구간 + trx3208 커널 패닉 건을 같이 묶어서 FW팀에 문의할 것을 추천.**

다음 사이클(cycle 6) 시작 예정: ~17:23. TC019 재발 여부 계속 추적.

## Cycle 6 (2026-09-24 17:24 ~ 18:45, 분석 직후) — 코드 수정 없음
결과: crx3212 30P/7F/4S, trx3208 34P/5F/4S(**TC019 재발 안 함**), vmc8pro 34P/3F/4S(가장 깨끗), xvm508 34P/3F/5S/**1장비오류**.

TC019은 이번엔 안 걸림(trx3208에서 정상 통과) — TC018→019 전환 자체가 구조적으로 고정 취약점은 아니라는 쪽에 무게. 이미 알려진 실패: TC013/TC020(crx, BOOT 미검출 baseline), TC021/22/23/25(네트워크), TC030(RTC).

**xvm508 새 장비오류: TC034 (ACC_CYCLE, SHUTDOWN 90s 미검출) + 직전 TC031도 실패(Loader Start 30s 미검출)**
- events.jsonl로 순서 확인: TC030(RTC 실패) → TC031(즉시 이어서 실패, ACC_CYCLE의 Loader Start 대기 30s 초과) → TC032(스킵) → TC034(장비오류, ACC_CYCLE의 SHUTDOWN 90s 초과). TC030 직후로 바짝 붙어서 실패가 연달아 남.
- 처음엔 "TC030 RTC 이슈 직후 몇 TC 동안 불안정해진다"는 가설을 세웠지만, **TC-ID 실행 순서상 TC030은 TC019보다 뒤에 옴** — 그런데 cycle 4/5의 TC018→019 장비오류는 TC030이 실행되기도 전에 일어난 일이라 이 가설과 안 맞음. 즉 "TC030 직후라서" 특정 인과관계가 있다기보다, **그냥 이 랙/FW가 하루 중 아무 때나 산발적으로 SHUTDOWN/Loader/BOOT 류 로그를 몇 초~몇십 초 늦게 찍거나 아예 재부팅이 불안정해지는 게 근본 성격**으로 보임 — cycle 4의 확인된 커널 패닉이 그 극단적인 사례고, 나머지는 정도가 약한 변주들.
- 코드 수정 안 함 — 이미 충분히 관용 처리가 들어가 있고, 더 늘리면 진짜 장애를 감추게 됨.

**누적 관찰(cycle 1~6)**: 장비오류/신규성 패턴 TC 목록 — TC123(c1, 고침), TC011(c3), TC003·TC019(c4, 커널패닉 확인), TC019·TC013(c5), TC031·TC034(c6). 매번 다른 TC라 특정 TC 결함이 아니라 전반적 신뢰성 이슈로 최종 판단. 연휴 후 사람 검토 시 이 목록 전체를 묶어서 FW팀에 전달 권장.

다음 사이클(cycle 7) 시작 예정: ~23:24.

## Off-cycle 런 (2026-09-24 20:12 ~ 21:32) — 자동 루프 밖에서 실행됨(사용자가 직접 확인차 돌린 것으로 추정), 간단 분류만
결과: crx3212 29P/8F/4S, trx3208 33P/5F/4S/1장비오류(TC001), vmc8pro 30P/6F/4S/1장비오류(TC037, 직전 TC036도 Loader Start 30s 미검출), xvm508 33P/5F/5S(가장 깨끗, known만).

새로 걸린 TC(TC009, TC001, TC036/TC037)도 전부 cycle 1~6에서 이미 확립한 "산발적 전반 신뢰성 이슈" 범주에 부합 — 코드 수정 없음. cycle 7 baseline은 이 런의 폴더 기준으로 잡음(원래 예정된 6시간 주기는 유지).

## Cycle 7 (2026-09-24 23:25 ~ 2026-09-25 00:45, 분석 직후) — 코드 수정 없음
결과: crx3212 32P/5F/4S(가장 깨끗), trx3208 32P/6F/4S/1장비오류(TC020), vmc8pro 30P/7F/4S, xvm508 32P/6F/5S.

전부 known 카테고리: TC021/22/23/25(네트워크), TC030(RTC), TC015/TC041(baseline), TC020(trx에서 장비오류, xvm에서는 일반 BOOT 미검출 — 누적 목록에 추가, 여전히 "매번 다른 TC" 패턴과 일치). 새로운 원인 없음, 추가 조치 없음.

다음 사이클(cycle 8) 시작 예정: ~05:25.

## Cycle 8 (2026-09-25 05:26 ~ 06:44, 분석 직후) — 코드 수정 없음, 가장 깨끗한 사이클
결과: crx3212 32P/5F/4S, trx3208 33P/6F/4S(장비오류 없음), vmc8pro 31P/6F/4S, xvm508 36P/2F/5S(최고 기록).

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC002(trx, BOOT 180s 미검출 — baseline 카테고리), TC014(vmc, 동일 카테고리). 장비오류 0건 — cycle 1~8 중 가장 깨끗함.

부가 관찰(기능적 문제 아님): trx3208 요약에 "FW ?"로 버전이 안 찍힘, xvm508 요약엔 FW 문자열 끝에 커널 dmesg 타임스탬프가 섞여 들어감(`1.1.0.RC2.A4[   36...`) — 둘 다 이미 알려진 "커널 dmesg와 앱 로그 라인이 섞이는" 캡처 노이즈의 변주로 보임, report.py의 FW버전 표시에만 영향, TC 판정 로직과는 무관. 코드 수정 안 함.

다음 사이클(cycle 9) 시작 예정: ~11:26.

## Cycle 9 (2026-09-25 11:27 ~ 12:48, 분석 직후) — 코드 수정 없음, 장비오류 0건
결과: crx3212 31P/6F/4S, trx3208 33P/6F/4S, vmc8pro 31P/6F/4S, xvm508 33P/5F/5S. 4개 보드 전부 장비오류 없음 — cycle 8에 이어 2연속 클린.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC020/TC027/TC004(각기 다른 보드, 짧은 타임아웃 내 로그 미검출 - 기존 baseline 카테고리와 동일 성격). 새로운 원인 없음.

다음 사이클(cycle 10) 시작 예정: ~17:27.

## Cycle 10 (2026-09-25 17:29 ~ 18:53, 분석 직후) — 코드 수정 없음, 장비오류 0건 (3연속 클린)
결과: crx3212 29P/8F/4S, trx3208 33P/6F/4S, vmc8pro 31P/6F/4S, xvm508 34P/4F/5S. 4개 보드 전부 장비오류 없음 — cycle 8,9,10 3연속.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC006/TC020/TC039(crx, baseline 카테고리), TC015(trx, baseline), TC008(vmc, baseline), TC013/TC014(xvm, baseline). 새로운 원인 없음.

## 연휴 후 수동 조치 2 (2026-09-28 11:57, 사용자 복귀 후)
- 백업: `automation/backups/manual_20260928_115719/conftest.py`
- **TC030을 `pytest.mark.xfail(strict=True)`로 표시하도록 `conftest.py`에 `pytest_collection_modifyitems` 훅 추가.** `case.tags`에 `regression_watch`가 있는 TC를 자동으로 xfail 처리.
  - 이유: 사용자가 report.py의 "회귀 감시 중" 섹션 분리로도 만족 못 하고 "그냥 성공을 보고 싶다"고 요청. TC030을 BLOCKED_BY로 완전히 빼는 건 FW 수정 감지 기능을 잃는 트레이드오프가 있어서, 대신 pytest 표준 관용구인 xfail(strict=True) 적용.
  - 동작: 예상대로 계속 실패하면 XFAIL로 집계되어 pytest 종료 코드(rc)에 영향 안 줌 → `run_all.py`가 rc==0이면 "성공"으로 표시하므로, TC030 외에 다른 실패가 없는 사이클은 이제 "성공"으로 뜸. 반대로 TC030이 실제로 통과해버리면(FW 수정됨) strict=True 때문에 그 자체가 실패로 뜨어 감지 기능은 유지됨.
  - `import conftest`로 문법 검증 완료. 실제 장비 재현 검증은 다음 수동 실행 결과로 확인 필요.
- 사용자 요청으로 병행 진행한 별도 조사(에이전트, 백그라운드): BLOCKED_BY="검증 조건 미정의 (로그 검증 가능성 있음)"인 23개 TC 전수를 20사이클치 누적 uart.log(4개 DUT, 총 300+ 런)와 대조해서 자동화 가능 여부 재평가. 결과: **0건 확정(CONFIRMED), 6건 부분적(PARTIAL), 9건 증거없음, 8건 로그로 검증 불가**로 결론. 상세:
  - PARTIAL 6건(TC073,079,089,124,151,170): 관련 로그는 찾았으나 발생률이 낮거나(TC124: ~80런 중 6회), 정상/비정상을 구분할 결정적 신호가 없거나(TC073: 정상 반복과 병리적 반복을 구분 못함), 현재 CHECK/ABSENT DSL로 표현 불가(빈도/카운트 기반 판정 필요).
  - NO EVIDENCE 9건(TC048,056,058,065,118,138,147,169,190): 관련 문자열이 전체 코퍼스에서 0건 검출(예: "qmicli", "QMI protocol error", "img prefix is not matching" 등 전혀 안 찍힘).
  - NOT VERIFIABLE 8건(TC087,091[중복아님-102],109,111,152,165,197 등): 물리적 조작(BSD 실제 감지 이벤트, Driver ID 카드 입력, FW 이미지 배치, FACTORY DEFAULT 버튼)이 전제조건인데 하니스의 ACTION이 ACC_CYCLE/SOFT_CYCLE 둘뿐이라 트리거 자체가 불가능. 단, TC102/109/152(Driver ID 관련)는 TC123 선례처럼 SHELL_CHECK로 driverid.ini를 직접 써서 시뮬레이션하는 방법이 있을 수 있어 후속 논의 가치 있음.
  - **결론: 이번엔 spec_v2.xlsx에 추가할 만한 확실한 후보가 없었음.** 억지로 추가하면 TC166/TC123 초반에 겪었던 "틀린 VALUE로 오탐" 문제를 반복할 위험이 큼. spec_v2.xlsx 변경 없음.

## 연휴 후 수동 조치 3 (2026-09-29 14:26) — CRX3212 FW 1.3.0.RC3(FOTA 후) 첫 실행, 실제 버그 발견+수정
사용자가 직접 `python run_all.py` 실행 (CRX3212/VMC8PRO는 그 사이 FOTA로 FW 갱신됨: CRX3212 1.3.0.RC3, VMC8PRO 1.3.0.RC4 — 이 하니스로는 처음 보는 FW 버전).

- `detail_report.md` 기능이 실제 장비에서 정상 동작 확인됨 (CRX3212 결과로 검증) — 통과 TC마다 몇 초에 어떤 로그 줄이 확인시켰는지 전부 남음.
- xfail(strict) 처리도 실제로 확인됨: pytest 최종 줄에 `3 failed, 29 passed, 8 skipped, 1 xfailed`로 TC030이 분리 집계됨. summary.txt에서도 실패 목록에서 완전히 빠짐(스킵 카운트에 흡수) — 다만 이 때문에 "회귀 감시 중" 섹션도 이제 안 뜨는 부작용 있음(아래 참고).
- **실제 버그 발견+수정: `ensure_login()`의 "Login incorrect" 오탐 (crx3212 TC009, TC014 재발)**
  - 증상: 두 TC 모두 `harness.dut.InfraError: 로그인 거부됨 (2회)`로 장비오류 처리. 직전 수신 로그가 전부 IP 카메라 ONVIF 인증 시도 로그(`(dvr_app) uri:->.../onvif/...`, `username:->admin`, `password:->admin`)였고, 그 직후 태그 없는 `Login incorrect` 한 줄이 단독으로 찍혀서 카운트됨.
  - 원인: `harness/dut.py`의 `ensure_login()`이 "Login incorrect" 문자열을 **state와 무관하게** 무조건 카운트하고 있었음. 2026-09-17에 이미 한 번 같은 증상(TC009)을 겪어서 `SRC_RE` 태그 필터를 넣어뒀는데, 이번엔 그 "Login incorrect" 줄 자체가 인터리빙으로 태그 접두사와 분리돼 필터를 피해감 — 기존 수정이 불완전했음.
  - 수정: `if "Login incorrect" in t:` → `if state == "PWD" and "Login incorrect" in t:` — 우리가 실제로 방금 비밀번호를 보낸 직후(PWD 상태)일 때만 카운트하도록 상태 기반으로 한 겹 더 걸렀다. 태그 유무에 의존하지 않아서 인터리빙에 안 흔들림. `import harness.dut`로 문법 검증 완료. 백업: `automation/backups/manual_20260929_142610/dut.py`. 실제 재현 검증은 다음 실행 결과로 확인 필요.
  - TC020(같은 run, "BOOT 180s 미검출")은 별개, 기존 baseline 카테고리.
- **후속 확인 필요**: xfail 처리로 TC030이 "skipped" outcome으로 넘어가면서 report.py의 "회귀 감시 중" 섹션 분리 로직이 더 이상 안 걸림(fails 리스트에 애초에 안 들어옴). 기능상 문제는 아니지만(사용자가 원한 "성공으로 보이기"는 오히려 더 잘 달성됨), detail_report.md의 TC030 헤더가 "SKIP"으로 뜨는 건 실제로는 실행되고 실패했다는 사실과 안 맞아 약간 혼란스러움 — 나중에 정리 여지 있음.

**최종 결과 (4개 전부 완료):**
| DUT | FW | 결과 | 비고 |
|---|---|---|---|
| CRX3212 | 1.3.0.RC3 (FOTA 신규) | 29P/3F/8S/1xfail | TC009·TC014 Login incorrect 버그 발견+수정, TC020 known |
| VMC8PRO | 1.3.0.RC4 (FOTA 신규) | 32P/0F/9S | 완전 클린 |
| TRX3208 | 1.3.0.RC4 (FOTA 신규) | 32P/2F/9S | TC020 known, TC034 기존 미스터리 재발(cycle 11과 동일 계열) |
| XVM508 | 1.1.0.RC2.A4 (변경 없음) | 32P/1F/9S/1xfail(+1장비오류 TC011) | soft_cycle() SHUTDOWN/BOOT 이중 미검출 — 기존 "산발적 신뢰성 이슈" 카테고리, forbidden 패턴 없음(커널 패닉 아님) |

4개 DUT 전부에서 `1 xfailed`로 TC030이 정상적으로 분리 집계됨 - xfail 기능 전 기종에서 확인 완료. `detail_report.md`는 CRX3212 기준으로 확인, 나머지도 동일 구조로 생성됨.

## 연휴 후 수동 조치 4 (2026-09-29 14:41) — TC034 "미스터리" 정정 및 해결
사용자가 "TC020,34가 아직도 FAIL"이라고 재질문 — TC034를 events.jsonl의 정확한 epoch 타임스탬프로 다시 대조.

- **cycle 11의 "TC034 미스터리"는 틀린 결론이었음, 정정함.** 이번(TRX3208, FW 1.3.0.RC4) 실행에서 TC034의 ACC_CYCLE 완료 시각(13:59:27.82) + 600s = 14:09:27.82 마감인데, 실제 `(IntDelete) DISK(INT) START OVERWRITE INIT!` 로그는 **14:10:44에 딱 76초 늦게** 찍힘 (uart.log 30건 전수 검색 + events.jsonl의 tc_start/action done 타임스탬프를 epoch→wall-clock 변환해서 정밀 대조, 이번엔 grep 줄번호 근접이 아니라 정확한 시각으로 확인함).
- cycle 11 당시 "로그엔 있는데 미검출 처리됐다"고 봤던 근거는 `failures/TC034.log` 슬라이스였는데, `_slice_failures()`가 이런 긴 타임아웃 실패에서 판정 시각을 못 잡으면 최근 400줄/1줄만 덤프하는 fallback 로직이 있어(오늘도 TC034.log가 1줄만 남음), 실제로는 다른 TC 구간의 성공 로그를 잘못 보고 "여기 있네"로 착각했을 가능성이 높음.
- **결론: 코드 버그 아니고, 그냥 이번엔 재부팅이 76초 더 걸린 것.** TC032/033처럼 "값 자체가 틀림"이 아니라 TC008/023 등처럼 "가끔 느려서 타임아웃 부족"인 케이스 — 근거가 명확해서 TIMEOUT 600→900s로 상향 조정함 (spec_v2.xlsx, row 78). `harness.spec.load()`로 검증 완료. 백업: `automation/backups/manual_20260929_144135/spec_v2.xlsx`.
- **부수 발견(별도 이슈, 아직 미수정)**: `harness/report.py`의 `_slice_failures()`가 긴 타임아웃 실패(600s+) 케이스에서 실패 로그 슬라이스를 제대로 못 잘라내는 경우가 있음(1줄만 남거나 엉뚱한 구간). `tc_steps` 이벤트가 이제 있으니 우선순위는 낮음(재현/원인 파악에 detail_report.md로 대체 가능) — 다만 failures/*.log 자체의 신뢰성 문제라 나중에 손볼 가치 있음.
- TC020은 여전히 하드웨어 잔여 노이즈(공유 USB-시리얼 브리지) 카테고리로 재확인 - 소프트웨어로 근본 해결 어려움, 조치 없음.

## 연휴 후 수동 조치 5 (2026-09-30) — 120s/180s 타임아웃 19개 TC 전수 감사 + 구조적 버그 발견/수정
사용자 요청으로 120/180s 쓰는 19개 TC를 363개 run 전수(2026-09-08~09-30) 대상 epoch 시각 대조 방식(TC034 때와 동일 방법론)으로 에이전트 감사. 결과를 직접 일부 검증(TC016 사례 events.jsonl 확인) 후 반영.

**중요 발견: TIMEOUT_FROM=ACTION 기준 시각 오염 버그 (TC016/017/018)**
- 증상: 이 3개 TC는 자체 ACTION이 없는데, `dut.last_action_t`(TIMEOUT_FROM=ACTION 기준 시각)가 리셋 안 되고 **직전 TC의 액션 완료 시각을 그대로 물려받음** — 심지어 그 직전 TC(TC013→014→015)가 자기 타임아웃 예산을 다 써버린 뒤였다면, TC016이 시작되는 순간 이미 데드라인이 지나있어 **폴링 시작도 못 하고 즉시(0.5초 만에) FAIL**.
- 직접 확인: `CRX3212\2026-09-08-16시47분09초\events.jsonl` — TC016의 `tc_start`(982.19s)~`step_done`(982.69s) 사이 0.5초 만에 `elapsed: 121.1`로 실패 처리됨. TC016 자신은 ACTION을 실행한 적이 없음(TC013/014/015만 SOFT_CYCLE 실행).
- 수정: `harness/verdict.py`의 `run_tc()`에 `if not tc.actions: dut.mark_action_done()` 추가 — `no_stimulus`(관찰모드) 분기에는 이미 있던 동일 패턴을 실제 자극 분기에도 적용. ACTION 없는 TC는 이제 자기 시작 시각을 기준으로 새로 잡음. `import harness.verdict`로 검증 완료. 백업: `automation/backups/manual_20260930_133410/verdict.py`.
- 이 구조는 TC013→020, TC026→028 등 다른 체인에도 잠재적으로 영향 줄 수 있으나(부가 발견), 이번 수정이 ACTION 없는 모든 TC에 일괄 적용되므로 별도 개별 대응 불필요.

**타임아웃 상향 (12개 TC, spec_v2.xlsx, 근거: 실제 지각 완료 확인, 유실 아님):**
TC001(180→300), TC002(180→270), TC006(120→300), TC009(180→270, 표본1 약함), TC011(120→150), TC012(180→330, 표본4 약함), TC013(120→210, step2만), TC014(120→210, step2만), TC015(120→210, step2만), TC019(180→210), TC020(180→400), TC028(180→300).

**⚠️ 적용 중 실수 발견/즉시 수정**: 첫 스크립트가 TC_ID만 매칭하고 스텝 번호를 안 가려서 TC001(step1~3, 원래 None/10/15초)과 TC013/014/015(step1, RECORD ON, 원래 30초)까지 같이 300/210으로 잘못 덮어씀. `harness.spec.load()`로 스텝별 값 재확인 중 발견, 즉시 원래 값으로 되돌리고 올바른 스텝(step4, step2)만 다시 확인 완료. **앞으로 TC_ID 기준 일괄 수정 시 반드시 STEP 번호까지 매칭할 것** (교훈으로 기록).

**타임아웃 조정 보류, 별도 기능 이슈로 의심 (조사 필요, FW팀 공유 권장):**
- **TC007** (MICOM_INFO/MICOM_ACC_CHANGE): 88건 조사 중 45건(51%)이 액션 완료 후 파일 끝까지 로그 자체가 전혀 없음(유실 아니라 진짜 미발생 의심). 단순 캡처 노이즈치고 비율이 너무 높음 — MICOM_ACC_CHANGE 이벤트가 특정 조건에서 아예 발생 안 하는 것일 수 있음.
- **TC027** (DSM statistics): 19건 중 12건(63%)이 동일 패턴(유실 아니라 DSM 서브시스템 미기동 의심). 정상 시 ~60초 주기로 계속 찍히는 로그인데 이 정도 비율로 전혀 안 나오는 건 캡처 문제로 보기 어려움.
- 둘 다 타임아웃을 늘려도 대부분 해결 안 됨 — 근본 원인 규명이 우선.

**TC 추가 후보 (신규 발견, 검토 가치 있음):**
- `(encode) Encoding Handle Status for 60 seconds` 로그가 60초 주기로 안정적으로 찍히며 채널별 vloss(프레임 드롭)/fps/bitrate 통계를 포함함 — 채널별 프레임 드롭 감시용 신규 TC 후보로 적합해 보임. 아직 스펙 설계/검증 전.

**손 안 댐 (증거 없음/부족):** TC010, TC113 — 감사 기간 동안 CHECK 타임아웃 실패 자체가 0건(전부 다른 유형인 "자극 실패"였음), 조정할 근거 없음.

## 연휴 후 수동 조치 6 (2026-10-01) — 어제 올린 타임아웃 일부 재실패, 정밀 재분석
새 FW(CRX3212/VMC8PRO/TRX3208 1.3.0.RC5, XVM508 3a60fa_260929_1)로 다시 실행한 결과 TC011/013/015/034가 또 실패 — events.jsonl epoch 타임스탬프로 재대조.

- **TC011(150→210 예정이었으나 실측 후 210 확정)**: UNMOUNT(SD)가 주기적(60~90초 간격)으로 찍히는 로그였음. 데드라인(150s)을 9.5초 차로 놓침 — 근소한 미스. 210s로 재상향.
- **TC013 step2(210→270)**: RECORD OFF(SD)도 동일 주기 로그, 데드라인을 13초 차로 놓침. 270s로 재상향.
- **TC015 step1(210→420)**: RECORD ON(HDD)을 218초 차로 크게 놓침(이전 감사의 max 348.6s와 일치하는 큰 변동성). 420s로 상향.
- **TC034(900s) — ⚠️ 재실패했지만 타임아웃을 더 늘리지 않기로 함.** 이번엔 "늦게 나옴"이 아니라 **TC034 자신의 ACC_CYCLE 완료 후 900초 전체 구간 동안 해당 로그가 통째로 안 나옴** — 다음 발생은 TC035(바로 다음 TC)의 완전히 별개인 새 리부팅 사이클에 속함(TC034 창과는 무관). 즉 이번엔 "유실"이 아니라 **이 사이클 자체에서 IntDelete 오버라이트 초기화가 애초에 발생하지 않은 것으로 보임** — 디스크 상태(사용량 임계치 등)에 따라 조건부로만 도는 로직일 가능성. 타임아웃을 아무리 늘려도 이런 유형의 미스는 해결 안 됨. 900s 유지, "완전 해결 불가, 잔여 이슈로 인정" 쪽으로 재분류.
- **TC018/TC019 (VMC8PRO) 신규 유형 확인**: 둘 다 spec-level CHECK 타임아웃이 아니라, SOFT_CYCLE/ACC_CYCLE 액션 자체의 내부 `boot_timeout_s`(하드코딩 180s, `harness/dut.py` DutConfig 기본값)를 못 맞춰서 "자극 실패"로 떨어짐. 이건 세션 초반부터 미답으로 남아있던 질문("boot_timeout_s도 올릴지")이었는데, 오늘 실측으로 재부팅이 180s를 넘는 사례가 실제로 또 나와서 **TC001의 BOOT 체크(180→300, 수동조치5)와 동일 근거로 `boot_timeout_s` 기본값도 180→300s로 상향**. 백업: `automation/backups/manual_20261001_110414/dut.py`.
- **참고(미해결 의문)**: 어제(9/30) 분명히 `harness.spec.load()`로 TC015 step1=30s(미변경 확인)까지 재검증했는데, 오늘 08:25 런의 실제 이벤트 로그엔 step1 timeout이 210s로 찍혀 있었음(원래 step1은 절대 210으로 바뀐 적이 없어야 함 - 9/30에 실수로 한 번 210이 됐다가 바로 되돌린 값과 공교롭게 일치). 지금(11시) 확인한 파일은 다시 30이었음. 정확한 원인(수동 편집/저장 타이밍 등) 특정 못 함 - **spec_v2.xlsx를 엑셀로 열어두는 동안 변경사항이 있었다면 그게 원인일 가능성 높음.** 지금은 올바른 값(420)으로 재확정했고, 앞으로 이런 불일치 발견되면 바로 알려달라고 안내함.

다음 사이클(cycle 11) 시작 예정: ~23:29.

## Cycle 11 (2026-09-25 23:29 ~ 2026-09-26 01:00, 분석 직후) — 코드 수정 없음, 장비오류 0건 (4연속 클린)
결과: crx3212 32P/5F/4S, trx3208 33P/6F/4S, vmc8pro 31P/6F/4S, xvm508 32P/6F/5S. 4연속 장비오류 0건.

기본 known: TC021/22/23/25(네트워크), TC030(RTC), TC004(baseline). **TC034이 trx3208·xvm508 두 보드에서 동시에 "600s 내 미검출"** — 좀 더 파봤음.

- TC034 = ACC_CYCLE 후 CHECK `(IntDelete) DISK(INT) START OVERWRITE INIT!` (TIMEOUT_FROM=ACTION, 600s).
- 두 보드 실패 로그(failures/TC034.log) 모두에서 이 문자열이 **실제로 존재함을 확인**(trx3208: T+43.7s, xvm508: T+38.3s, 둘 다 `(LogWriter) BOOT`보다도 먼저 찍힘). 하니스 구조상 `action_buf`가 자극(ACC_CYCLE) 구간 로그를 보관해뒀다가 CHECK가 먼저 그 버퍼부터 훑고(verdict.py `_await_one`), 그다음에야 라이브 로그를 기다리는 구조라 이론적으로는 놓칠 이유가 없어 보임 — 버퍼 크기(4000줄, 초과시 앞 1000줄 폐기)도 이 구간 로그량(로그인까지 ~400줄 수준)을 훨씬 웃돎.
- 즉 **"왜 실패했는지 코드 로직만 봐서는 설명이 안 됨** — 추측성 코드 수정은 하지 않음. 실제 라이브 실행 중 `action_buf`/`_recording` 상태를 찍어보는 등 별도 디버깅이 필요한 사안으로 남겨둠. 연휴 후 사람이 살펴볼 것 권장(단순 known-issue로 묻지 말고 재현 스크립트로 따로 볼 가치 있음).

다음 사이클(cycle 12) 시작 예정: ~05:30.

## Cycle 12 (2026-09-26 05:31 ~ 06:51, 분석 직후) — 코드 수정 없음, 장비오류 0건 (5연속 클린)
결과: crx3212 32P/5F/4S, trx3208 33P/6F/4S, vmc8pro 33P/4F/4S, xvm508 33P/5F/5S. 5연속 장비오류 0건.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC041(baseline). 새로운 원인 없음.

다음 사이클(cycle 13) 시작 예정: ~11:31.

## Cycle 13 (2026-09-26 11:32 ~ 12:53, 분석 직후) — 코드 수정 없음, 5연속 클린 종료
결과: crx3212 32P/5F/4S, trx3208 32P/6F/4S/1장비오류(TC015), vmc8pro 29P/8F/4S, xvm508 34P/3F/5S/1장비오류(TC020).

TC015·TC020 둘 다 이미 누적 목록에 있던 TC(TC015: baseline 잔여미검출, TC020: cycle 7에서도 장비오류였음) — 새 패턴 아님, 기존 "산발적 전반 신뢰성 이슈" 결론 유지. 나머지도 전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC004/TC006/TC027/TC028(baseline 카테고리). 코드 수정 없음.

다음 사이클(cycle 14) 시작 예정: ~17:32.

## Cycle 14 (2026-09-26 17:34 ~ 18:56, 분석 직후) — 코드 수정 없음, 장비오류 0건
결과: crx3212 32P/5F/4S, trx3208 32P/7F/4S, vmc8pro 30P/7F/4S, xvm508 32P/6F/5S. 장비오류 없음.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC004/TC039/TC006/TC028/TC041(각기 다른 보드, 기존 baseline 카테고리). 새로운 원인 없음.

다음 사이클(cycle 15) 시작 예정: ~23:34.

## Cycle 15 (2026-09-26 23:35 ~ 2026-09-27 00:57, 분석 직후) — 코드 수정 없음, 장비오류 0건
결과: crx3212 30P/7F/4S, trx3208 34P/5F/4S(가장 깨끗), vmc8pro 29P/8F/4S, xvm508 32P/6F/5S. 장비오류 없음.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC013/TC028(crx, BOOT미검출 baseline), TC006/TC011/TC020(vmc, 같은 카테고리 3건 겹침 - 그래도 known), TC041(baseline). 새로운 원인 없음.

다음 사이클(cycle 16) 시작 예정: ~05:35.

## Cycle 16 (2026-09-27 05:37 ~ 06:57, 분석 직후) — 코드 수정 없음, 장비오류 0건
결과: crx3212 31P/6F/4S, trx3208 33P/6F/4S, vmc8pro 29P/8F/4S, xvm508 36P/2F/5S(최고 기록). 장비오류 없음.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC039(baseline), TC041(baseline), TC007/TC013/TC027(vmc, BOOT미검출 baseline 3건 겹침). 새로운 원인 없음.

다음 사이클(cycle 17) 시작 예정: ~11:37.

## Cycle 17 (2026-09-27 11:38 ~ 12:59, 분석 직후) — 코드 수정 없음
결과: crx3212 31P/6F/4S, trx3208 34P/5F/4S(가장 깨끗), vmc8pro 31P/6F/4S, xvm508 32P/5F/5S/1장비오류(TC014).

TC014 장비오류는 기존 "산발적 전반 신뢰성 이슈" 패턴과 동일 성격(누적 목록에 추가). 나머지 전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC015/TC028(baseline). 새로운 원인 없음.

다음 사이클(cycle 18) 시작 예정: ~17:38.

## Cycle 18 (2026-09-27 17:39 ~ 19:03, 분석 직후) — 코드 수정 없음, 장비오류 0건
결과: crx3212 30P/7F/4S, trx3208 33P/6F/4S, vmc8pro 30P/7F/4S, xvm508 31P/7F/5S. 장비오류 없음.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC039/TC006/TC041/TC012/TC013(baseline). TC166이 crx3212·vmc8pro 두 보드에서 "BOOT 180s 미검출"로 실패했는데, 이번 세션에서 고쳤던 WD 레지스트리 값(WD:\d+) CHECK 자체가 아니라 그 앞의 재부팅 자체가 늦어진 것 — 기존 BOOT미검출 baseline 카테고리와 동일, 회귀 아님. 새로운 원인 없음.

다음 사이클(cycle 19) 시작 예정: ~23:39.

## Cycle 19 (2026-09-27 23:40 ~ 2026-09-28 01:00, 분석 직후) — 코드 수정 없음
결과: crx3212 30P/7F/4S, trx3208 33P/6F/4S(가장 깨끗), vmc8pro 30P/5F/4S/**2장비오류**(TC002,TC013), xvm508 33P/5F/5S.

vmc8pro가 이번 사이클 조금 거칠었음(TC001 Loader Start 30s 미검출, TC002·TC013 장비오류, FW 버전도 cycle 8때처럼 "FW ?"로 안 찍힘) — 전부 기존에 확인한 "산발적 전반 신뢰성 이슈" + "커널dmesg/앱로그 인터리빙으로 FW버전 파싱 실패" 카테고리와 동일. 새 원인 아님. 나머지 known: TC021/22/23/25(네트워크), TC030(RTC), TC006/TC007/TC037(baseline).

**종료일이 가까워짐(2026-09-29 00:00)** — 다음 사이클(cycle 20, ~05:40)부터 남은 사이클 수를 계속 체크할 것.

다음 사이클(cycle 20) 시작 예정: ~05:40.

## Cycle 20 (2026-09-28 05:41 ~ 07:02, 분석 직후) — 코드 수정 없음, 장비오류 0건
결과: crx3212 32P/5F/4S, trx3208 33P/6F/4S, vmc8pro 29P/8F/4S, xvm508 33P/5F/5S. 장비오류 없음.

전부 known: TC021/22/23/25(네트워크), TC030(RTC), TC006/TC004/TC028/TC036(baseline). 새로운 원인 없음.

다음 사이클(cycle 21) 시작 예정: ~11:41. (남은 사이클: 이번 포함 앞으로 최대 3~4회, 종료일 2026-09-29 00:00)

## 연휴 후 수동 조치 (2026-09-28 09:17, 사용자 복귀 후 자동 루프 중단하고 직접 진행)
- 백업: `automation/backups/manual_20260928_091759/spec_v2.xlsx`
- TC021/22/23/25(네트워크 장애 재현 4개 TC) BLOCKED_BY 처리 — "자극 설계 미완료 (네트워크 장애 재현 수단 없음, 보류 확정)". 이유: 회귀 감시 목적(TC030)과 성격이 달라 known_issues.yaml 필터링 대상이 아니고, 자극 자체가 없어 계속 타임아웃만 나던 상태라 BLOCKED_BY로 실행 자체를 스킵.
- TC030(RTC 회귀 감시)은 의도적으로 손대지 않음 — known_issues.yaml에도, spec의 BLOCKED_BY에도 넣지 않음. FW팀이 고치면 자동으로 통과로 바뀌어야 하므로 계속 실행·실패 상태 유지.
- `harness.spec.load()`로 재검증 완료.

## 신규 TC209 추가: DRV_Encoding_FrameLoss_Monitor (2026-10-06, HANDOFF.md TC 추가 후보 1번)
- 백업: `automation/backups/20261006_103851/spec_v2.xlsx.bak`
- 배경: `(encode) ====== Encoding Handle Status for 60 seconds` 로그가 4개 DUT 전부(vmc8pro/crx3212/trx3208/xvm508)에서 60초 주기로 안정적으로 찍히며, 채널별 vloss(N/Y)·frame(fps,I)·해상도·bitrate를 담고 있음을 실측 확인. 프레임 드롭 감시용 신규 TC로 반영.
- 설계 (PRODUCT=`*`, TAG=`encode,regression`):
  - STEP0 ACTION=ACC_CYCLE
  - STEP1 CHECK `(LogWriter) BOOT` TIMEOUT=300(ACTION) — boot_timeout_s 300s와 동일 기준(TC001 전례)
  - STEP2 CHECK `(encode) ====== Encoding Handle Status for 60 seconds` TIMEOUT=180(PREV_STEP) — BOOT→최초 encode 로그 간격 실측 56~132s(4개 DUT), 여유있게 180s
  - STEP3 CHECK 동일 VALUE 재확인, TIMEOUT=90(PREV_STEP) — 아래 "설계 함정" 참고
  - STEP4 ABSENT SCOPE=TC, REGEX `\(encode\)\s+\d+:\s+Y\s+[1-9]` — Rec Ch/Net Ch 공통 포맷에서 비활성 채널은 항상 `vloss=Y` + `frame=0`이라 `[1-9]`로 좁혀 오탐 방지
- **설계 함정 발견/수정**: 처음엔 STEP2(헤더 줄 매칭) 하나로 끝내고 바로 STEP3(ABSENT)로 넘어가게 짰더니, STEP2가 "===== Encoding Handle Status ====" 헤더 줄에서 매칭되는 즉시 TC가 끝나버려 그 뒤에 흐르는 실제 채널 데이터 줄(vloss 값이 들어있는 부분)이 ABSENT 스캔 구간에서 통째로 빠지는 문제가 있었음. 가짜 드롭 라인을 주입한 로그로 돌려봤더니 FAIL 안 뜨고 통과해버려서 발견. STEP3에 "같은 로그의 다음 주기 발생"을 한 번 더 CHECK로 걸어 그 사이 채널 데이터 블록 전체가 ABSENT 스캔 대상에 들어가도록 수정.
- 검증: vmc8pro 기존 로그(`artifacts/vmc8pro/uart.log`)를 `--mode offline --replay ... --no-stimulus -k TC209`로 재생 — 원본 그대로는 PASS, 활성 채널에 `vloss=Y`+프레임수>0 가짜 라인을 주입한 로그는 FAIL(ABSENT 위반으로 정확히 해당 라인 지목) 확인.
- `harness.spec.load()`로 재검증 완료 (TC209, 5스텝 정상 파싱).
- **별개로 발견한 기존 버그(이번 작업 범위 아님, 수정 안 함)**: `conftest.py`의 `dut` 픽스처 offline 분기(mode=="offline")는 `OfflineDut`을 만들 때 `--no-stimulus` 옵션을 전혀 반영하지 않음(live 분기에만 `d.no_stimulus = ...` 설정 있음). 그 결과 offline+`--no-stimulus` 조합에서도 `OfflineDut.do_action()`이 실제로 로그에서 ACC_CYCLE 앵커(`(micom) ACC Remove`)를 찾으려 시도함 — crx3212/trx3208 로그로 TC209(및 기존 TC001)를 같은 옵션으로 돌렸더니 "로그에서 자극 지점을 못 찾음"으로 반복 실패(vmc8pro/xvm508은 우연히 통과). FileLogSource가 파일을 스레드로 채우는 속도와 `do_action`의 `next_line(0)`(즉시 읽기, 못 찾으면 바로 DutTimeout) 소비 속도 간 경합으로 보임. 실제 운영(live 모드)에는 영향 없음 — `--no-stimulus`는 live 분기에선 정상 적용됨. offline 재생으로 신규 TC를 검증할 땐 이 한계를 감안해서 DUT를 바꿔가며 재현성을 확인할 것.

## Driver ID (TC102/TC109/TC152) 라이브 탐색 — 자동화 불가 확정 (2026-10-06)
- 배경: HANDOFF.md "TC 추가 후보" 2번. TC123(SHELL_CHECK로 `/tmp/system/actual_setting.ini` 직접 조작)처럼 Driver ID 변경도 셸로 흉내낼 수 있는지 조사.
- GitLab(`fw/dashcams/ithaca`, 브랜치 `ithaca_2.0.x`) 소스 추적 결과:
  - Driver ID 변경은 RFID 카드 태그(`app/src/dr_app/MicomThread.cpp`, 시리얼 카드리더 `mExtDevice1`/`mNFC`) 또는 QR 코드 스캔(`app/src/dr_app/QRcodeThread.cpp`, 카메라로 `@@@@@ Decoded QR code` 디코딩)이라는 순수 하드웨어 입력 이벤트로만 트리거됨.
  - 둘 다 `CGlobalSystem::SetDriverID()`(`app/lib/globalSystem.cpp:852`)를 호출하는데, 이 함수는 런타임 메모리 변수(`mDriverID`)만 바꾸고 디스크 설정파일을 읽거나 쓰지 않음 — TC123과 달리 셸로 미리 써둘 대상 파일 자체가 없음.
  - `app/src/net_dms4/uploader.cpp`의 `OnDriveData()`가 "새 ID 프레임"(`DRV_EXTRA_NEW_ID`)을 감지하면 `CallNewDrvTrigger()`로 즉시 업로드 트리거 (로그: `interval trigger HH:MM:SS`, 단 주기 트리거와 공유돼서 그것만으론 구분 안 됨).
  - 실제 crx3212 부팅 로그에 `/mnt/mmc1/device_info/driverid.ini` 파일 경로가 등장하지만, 이건 EMMC 디스크 마운트 때마다 지웠다 재확인하는 부팅 1회성 초기화 로직(`EmmcProbe`/`DiskMgr.cpp::SetDrvInfo`)일 뿐 RFID/QR 실시간 트리거 경로와 무관.
- 라이브 콘솔(COM41/COM42) 탐색 시도: `crx-continuous`(`continuous_log.py`, 와치독 있음 — 죽이면 자동 재시작됨)가 포트를 점유 중이라 처음엔 열리지 않았고, 사용자 승인 하에 crx3212/trx3208용 프로세스를 잠시 중지→콘솔 확인→재시작함. 콘솔 자체는 열렸지만 로그인 프롬프트/echo 응답이 전혀 없어(디버그 로그 전용 출력으로 보임) 셸 명령까지는 못 들어감 — 더 깊이 들어가려면 Ctrl+C 등으로 포그라운드 프로세스를 건드려야 하는데 운영 중인 dvr_app을 방해할 위험이 있어 중단. 작업 종료 후 4개 DUT 모두 원상 복구 확인(continuous 로그 정상 갱신 중).
- 결론: TC77/95/131/186과 같은 범주(물리적 조작 전제조건, 구조적 자동화 불가)로 최종 분류. `spec_v2.xlsx`의 TC102/TC109/TC152 BLOCKED_BY를 위 근거로 구체화함. `project_crx_harness_not_automatable.md`에도 반영.
- `harness.spec.load()`로 재검증 완료.

## harness/dut.py 버그 수정: ensure_login() 의 echo 마커가 로그인 계정명 자리로 흘러들어가는 문제 (2026-10-06)
- 배경: 11:59 전체 4대 실행 결과 전수 분석 중 crx3212 TC039 가 "로그인 거부됨(2회)" InfraError 로 실패. 같은 실행에서 "Login incorrect"가 총 4번 발생(그중 3번은 재시도로 통과, TC039만 재시도도 실패).
- 원인: `ensure_login()`의 `elif state in ("IDLE", "PWD") and prompt_rx.search(t):` 분기(dut.py 339번 줄 부근)가 `#`/`$` 로 끝나는 로그 조각을 보자마자 **즉시** `echo PRB_xxx_OK` 마커를 전송했음. 로그가 쏟아지는 환경에서 이 조각 바로 뒤에 `login:` 프롬프트가 이어지면, 이미 전송한 마커 문자열이 그 프롬프트의 계정명 자리로 들어가 버림 — 실제 uart.log 증거: `CRX3212 login: echo PRB_876335_OK` (echo 문자열이 login: 프롬프트에 바로 붙어서 찍힘). 그 뒤 Password 입력도 꼬여서 "Login incorrect"로 이어짐.
- 수정: SHELL 후보로 전환은 하되(`state="SHELL"`), echo 마커 전송은 그 자리에서 하지 않고 tag를 None으로 둔 채 넘김 — 실제 전송은 기존에 있던 "3초간 추가 로그 없이 조용함" 분기(`line is None` 시 `state=="SHELL"`이면 echo 전송)로 미룸. 그 사이 `login:`/`Password:` 가 오면 해당 분기가 먼저 걸려 상태가 LOGIN/PWD 로 바로 정정되므로 마커가 끼어들 틈이 없어짐.
- `python -c "import harness.dut"` 로 문법 검증 완료. 실제 장비 재현 검증은 다음 실행 결과로 확인 예정 — crx3212 로그인 거부 재발 여부를 지켜볼 것.
- **참고(VMC8PRO TC001 재분석, 중요 정정)**: 같은 날 TC001(vmc8pro) "ACC Remove도 SHUTDOWN도 안 나왔다"는 InfraError를 처음엔 "신호가 아예 없었다"고 결론 내렸으나, 전체 uart.log를 epoch 대조로 다시 보니 **ACC Remove 자체는 실제로 로그에 있었음** — 다만 자극 시작(11:59:14.73)으로부터 acc_remove_timeout_s(15s)를 훨씬 넘겨 약 328초 뒤에야 나타났고, SHUTDOWN도 마찬가지로 지각함. 같은 재부팅 사이클에서 `(LogWriter) BOOT` 로그도 함께 누락됨(FW_VERSION은 찍혔는데 BOOT만 없음). 왜 이렇게 지각했는지(PDU 통신 지연 vs 로그 캡처 파이프라인 지연 vs FW 자체 지연)는 `harness/pdu.py`의 재시도/verify 타임아웃 값(수 초 단위)만 봐서는 설명이 안 돼 아직 단일 원인을 특정 못함 — 기존 "간헐적 캡처 유실" 카테고리의 더 극단적인 사례로 잠정 분류, 추가 재현 시 재조사 필요. **"신호가 전혀 없다"는 이전 결론은 철회.**
- **추가 발견(같은 분석 중): `continuous_log.py`(crx-continuous 상시 프로그램)가 4대 DUT 전부에서 COM 포트를 상시 점유 중인데, 이번 11:59 실행이 `--source direct`(기본값)로 돌아서 포트 공유 경합이 있었음을 확인.** 사용자 확인 결과 동일 가설 제기 → TC001 지연/BOOT 누락, TC006/TC002 간헐적 미검출, ensure_login 버그가 유독 자주 터진 것 전부 이 경합으로 설명 가능. **대응: 2026-10-06 18:00경부터 `--source daemon` 필수 + 2시간 주기 자동 회귀 루프 가동 시작**(`automation/PLAYBOOK.md`, `state.json` 참고. 종료 2026-10-07 09:00).

## Cycle 0 (2026-10-06, 사용자가 16:05 직접 `--source daemon` 실행, 2시간 주기 루프의 시작점)
- 결과: crx3212 31P/2F(TC006,TC039) · trx3208 34P/1F(TC015) · vmc8pro 31P/2F(TC004,TC020) · xvm508 34P/0F.
- **신규 버그 확정 및 수정: `config/duts.yaml`의 `boot_timeout_s` 가 여전히 180 이었음.** 2026-10-01에 `harness/dut.py`의 `DutConfig.boot_timeout_s` 클래스 기본값은 180→300으로 올렸지만, `duts.yaml`의 `defaults.boot_timeout_s: 180` 명시값이 그 기본값을 덮어써서 **실제로는 계속 180이 적용되고 있었음** — "180→300 상향" 자체가 절반만 적용된 미완성 수정이었음. 증거: TC020(vmc8pro)이 SOFT_CYCLE 액션 내부 BOOT 대기에서 `패턴 미검출 (180s): \(LogWriter\) BOOT`로 실패 — TC020 자체의 spec TIMEOUT(400s, step1 `(RecExt) close record file(`)과 무관한 메시지라 액션 내부 타임아웃임이 명확. `config/duts.yaml`의 `boot_timeout_s`를 300으로 수정 완료. 백업: `automation/backups/cycle0_20261006_181718/`. `python -c "import yaml; ..."`로 값 반영 확인.
  - 참고: `harness/duts.yaml`이라는 안 쓰이는 중복 파일이 있음(아무 코드에서도 참조 안 됨, grep 확인) — 혼동 소지 있으나 이번 사이클 범위 밖이라 안 건드림.
- **나머지(TC006/TC039/TC004/TC015)는 기존 "산발적 랜덤 미검출" 카테고리로 판단, 수정 안 함(기록만)**:
  - TC006(CRX3212, NET_IGNITION_INIT 300s 미검출): 오늘 11:59 실행 때도 TRX3208에서 같은 TC가 같은 사유로 실패했음(그때는 direct 모드+포트경합 의심). 이번엔 daemon 모드인데도 재현됨, DUT만 바뀜 — "포트경합이 유일한 원인은 아니다"는 신호지만, 아직 2회뿐이고 매번 다른 DUT/다른 TC가 랜덤하게 걸리는 기존 패턴과 일치해 추가 조치 없이 관찰만 지속.
  - TC039(CRX3212, 600s 내 미검출): **로그인 거부(ensure_login 버그) 재발 없음 — 수정 유효성 확인됨(좋은 신호).** 이번엔 순수 CHECK 타임아웃(ExtProbe 디스크 프로브 단계 중 하나)으로 실패, 산발적 미검출로 분류.
  - TC004(VMC8PRO, RECORD ON(SD) 30s 미검출): step0(SOFT_CYCLE)·step1(240s)은 통과했으니 boot_timeout_s와 무관, 디스크 마운트 지연 등으로 추정. 기존 baseline 랜덤 미검출 범주.
  - TC015(TRX3208, 420s 내 미검출): 메모리상 TC015는 vmc/xvm 쪽 baseline 기록이었는데 trx3208에서도 같은 성격으로 재현 — 기존 baseline 범주에 trx3208도 추가해서 관찰.
- `harness.spec.load()` 영향 없음(spec 변경 없음, duts.yaml만 수정). 다음 사이클(cycle 1)은 이 분석 직후 바로 시작.

## Cycle 1 (2026-10-06 18:18 ~ 19:38, daemon 모드)
- 결과: crx3212 33P/0F · trx3208 35P/0F · vmc8pro 31P/2F(TC002,TC013) · xvm508 34P/0F. **4대 중 3대 완전 통과** — 오늘 11:59 direct 모드 실행(4대 전부 1~2건씩 실패) 대비 뚜렷하게 개선됨. daemon 모드 전환 효과로 잠정 판단.
- TC002(vmc8pro, FW_VERSION 270s 미검출): 오늘 두 번째 관찰(오전엔 xvm508). 기존 "산발적 랜덤 미검출" 카테고리, 수정 안 함.
- TC013(vmc8pro, RECORD ON(SD) 270s 미검출, RECORD OFF(SD)는 PASS): **주목할 패턴** — cycle 0의 TC004(vmc8pro, RECORD ON(SD) 30s 미검출)와 같은 성격이 같은 DUT에서 2회 연속 재현됨. 같은 run 안에서 TC014(EMMC)/TC015(HDD)의 RECORD ON/OFF는 전부 정상 PASS — SD만 유독 불안정. 아직 2회뿐이라 수정은 보류하지만, **"vmc8pro RECORD ON(SD) 로그가 다른 디스크 대비 간헐적으로 더 잘 빠진다"는 가설을 메모리에 남겨 다음 사이클에서 재현되는지 계속 볼 것.**
- 확실한 수정 없음(둘 다 애매한 범주). 다음 사이클(cycle 2)은 이 분석 직후 바로 시작.

## Cycle 2 (2026-10-06 20:22 ~ 21:47, daemon 모드)
- 결과: crx3212 32P/1F(TC039) · trx3208 34P/1F(TC004) · vmc8pro 32P/1F(TC036) · xvm508 34P/0F. 매번 다른 TC가 1건씩 걸리는 기존 baseline 산발적 패턴 유지(cycle1보다 소폭 증가했으나 direct 모드 때의 4대 전체 패턴과는 거리가 있음).
- **TC039(crx3212) 3번째 관찰(오전 로그인거부 1회 + cycle0 600s미검출 + 이번 600s미검출), cycle1에서는 PASS.** 완전 100% 재현은 아니지만 crx3212에서 유독 자주 걸리는 경향 — 계속 추적.
- **vmc8pro RECORD ON(SD) 가설 기각**: 이번 cycle에서 TC004 RECORD ON(SD) 정상 PASS 확인 — cycle0/1의 2회 연속은 우연이었던 것으로 판단, 더 이상 "SD 특이적" 가설 유지 안 함.
- TC004(trx3208, 240s 미검출), TC036(vmc8pro, "vo_rear_rca is 2" 60s 미검출)은 둘 다 신규 조합이지만 1회성이라 기존 산발적 카테고리로 분류, 수정 안 함(기록만).
- 확실한 수정 없음. 다음 사이클(cycle 3) 바로 시작.

## Cycle 3 (2026-10-06 22:25 ~ 23:47, daemon 모드)
- 결과: crx3212 33P/0F · trx3208 35P/0F · vmc8pro 32P/1F(TC006) · xvm508 34P/0F. **3대 완전 통과, 1건만 산발적.**
- TC006(vmc8pro, NET_IGNITION_INIT 300s 미검출): 기존 패턴 재확인(지금까지 crx3212 2회, trx3208 1회, 이번에 vmc8pro) — "모든 제품에서 랜덤하게 걸리는 산발적 미검출"로 재확인, 수정 안 함.
- TC039(crx3212)는 이번엔 PASS — 3연속 중 2회 실패했던 경향이 이번엔 안 보임, 100% 재현 아님을 재확인.
- 확실한 수정 없음. 다음 사이클(cycle 4) 바로 시작.

## Cycle 4 (2026-10-07 00:27 ~ 01:51, daemon 모드)
- 결과: crx3212 32P/0F/1장비오류(TC017) · trx3208 34P/1F(TC034) · vmc8pro 32P/1F(TC006) · xvm508 34P/0F. 전부 기존에 이미 알려진 범주 — 새 이슈 없음.
- TC017(crx3212, ACC Remove/SHUTDOWN 둘 다 안 나옴, CH8): TC001(2026-10-06 11:59, direct 모드)과 동일 패턴이 **daemon 모드에서도 재현** — 포트경합이 유일한 원인이 아니라 랙 자체의 근본적 불안정성(CP2108 공유 하드웨어 노이즈 추정, 기존 결론)이 맞다는 걸 재확인. 수정 안 함.
- TC034(trx3208, 900s 내 미검출): 메모리에 이미 기록된 "조건부 미발생(디스크 사용량 임계치 등 조건부 로직 추정, 타임아웃 늘려도 해결 안 될 수 있음)" 기존 이슈 그대로 재현. 재조사 안 함.
- TC006(vmc8pro): 5번째 관찰(crx3212×2, trx3208×1, vmc8pro×2) — baseline 패턴으로 완전히 자리잡음.
- 확실한 수정 없음. 다음 사이클(cycle 5) 바로 시작.

## Cycle 5 (2026-10-07 02:29 ~ 03:48, daemon 모드)
- 결과: crx3212 32P/1F(TC039) · trx3208 35P/0F · vmc8pro 32P/1F(TC017) · xvm508 34P/0F.
- TC039(crx3212): 4번째 관찰, 기존 패턴 그대로.
- TC017(vmc8pro, "패턴 미검출 (300s): `\(LogWriter\) BOOT`"): TC017 자신의 spec CHECK(`(RecExt) @@@ Create File:`, 120s)가 아니라 **ACC_CYCLE 액션 내부**(acc_cycle 의 재부팅 완료 대기, `boot_timeout_s`)에서 실패 — cycle4의 crx3212 TC017(ACC Remove/SHUTDOWN 안 나옴)과 마찬가지로 "우연히 ACC_CYCLE 차례였던 TC가 TC017"이었을 뿐, TC017 고유의 문제가 아니라 ACC_CYCLE 공통 액션의 산발적 불안정성. **boot_timeout_s=300 으로 올린 지 5사이클 만에 300초도 못 맞춘 사례가 나왔다는 점은 신경 쓰이지만, 1회성이라 타임아웃을 더 올리지 않고 관찰만 지속(이미 "타임아웃 늘려도 해결 안 되는 경우가 많다"는 선례 있음).**
- 확실한 수정 없음. 다음 사이클(cycle 6) 바로 시작.

## Cycle 6 (2026-10-07 04:32 ~ 05:54, daemon 모드)
- 결과: crx3212 32P/1F(TC006,6번째) · trx3208 33P/2F(TC034,TC041) · vmc8pro 32P/1F(TC010) · xvm508 34P/0F.
- TC006(crx3212): 6번째 관찰, baseline 그대로.
- TC034(trx3208): 기존 "조건부 미발생" 이슈 재현.
- TC041(trx3208, 60s 내 미검출): 메모리에 이미 "TC014/TC041 잔여 랜덤 미검출 baseline"으로 기록된 기존 패턴 그대로.
- TC010(vmc8pro, "패턴 미검출 (300s): BOOT"): cycle5의 TC017(vmc8pro)과 **같은 성격(ACC_CYCLE/SOFT_CYCLE 내부 boot_timeout_s 300s 미달)이 같은 DUT(vmc8pro)에서 2연속 사이클째 재현.** "vmc8pro가 다른 3대보다 재부팅이 유독 느리거나 BOOT 로그가 더 자주 늦는다"는 가설이 생기지만, 정확히 몇 초 뒤에 나왔는지 실측하지 않아 "확실한 수정" 근거는 아직 부족 — 타임아웃을 또 올리지 않고 **vmc8pro 전용으로 패턴이 계속되는지만 추적**(실측 근거 쌓이면 boot_timeout_s를 DUT별로 분리하거나 더 올리는 걸 재검토).
- 확실한 수정 없음. 다음 사이클(cycle 7) 바로 시작.

## Cycle 7 (2026-10-07 06:34 ~ 07:53, daemon 모드) — 이번 루프의 마지막 사이클
- 결과: crx3212 31P/2F(TC039,TC040) · trx3208 33P/1F/1장비오류(TC007,TC008) · vmc8pro 31P/2F(TC013,TC113) · xvm508 34P/0F.
- TC039(crx3212, 5번째), TC008(trx3208, ACC Remove/SHUTDOWN 둘 다 안 나옴 — TC001/TC017 과 동일 기존 패턴), TC013(vmc8pro, RECORD ON/OFF(SD) 계열 재현): 전부 기존 알려진 범주.
- TC040(crx3212, "패턴 미검출 (90s): SHUTDOWN")·TC007(trx3208, "패턴 미검출 (30.0s): Loader Start"): 액션 내부(shutdown_pattern/loader_pattern) 타임아웃 — ACC Remove/SHUTDOWN/BOOT 미검출과 같은 "액션 내부 신호 산발적 지연·누락" 큰 카테고리에 속함, 새로운 유형 아님.
- **TC113(vmc8pro, "패턴 미검출 (300s): BOOT") — vmc8pro의 ACC_CYCLE/SOFT_CYCLE 내부 `boot_timeout_s`(300s) 미달이 cycle5(TC017)·cycle6(TC010)·cycle7(TC113) 로 3사이클 연속 재현.** 4대 중 vmc8pro에서만 이 패턴이 나타남(다른 DUT는 0회). 이제 "완전 우연"으로 보기 어려운 수준 — **다음에 이어서 볼 사람은 이 가설부터 검증할 것: vmc8pro 실제 로그에서 재부팅 시작~BOOT 사이 걸린 시간을 실측해서 (a) 진짜로 300s를 넘기는 건지 (b) BOOT 로그 자체가 간헐적으로 유실되는 건지 구분 — (a)면 vmc8pro 전용으로 boot_timeout_s를 추가로 올리는 걸 검토, (b)면 기존 "간헐적 캡처 유실" 카테고리로 편입.** 아직 코드/스펙 수정은 안 함(실측 전).
- 확실한 수정 없음.

## 2시간 주기 자동 회귀 루프 종료 (2026-10-07 08:37, 예정된 종료 시각 09:00 근접)
- 총 8회 실행(cycle 0~7, 2026-10-06 16:05 ~ 2026-10-07 07:53), cycle 1부터 daemon 모드로 전환.
- **확정 수정 2건**: ① `harness/dut.py`의 `ensure_login()` 이 echo 마커를 로그인 프롬프트 계정명 자리로 흘려보내던 버그(cycle 이후 재발 0회, 수정 유효성 확인됨). ② `config/duts.yaml`의 `boot_timeout_s` 가 180으로 남아있던 설정 불일치(300으로 수정).
- **daemon 모드 전환 효과 확인**: direct 모드였던 10/6 11:59 실행(4대 전부 1~2건씩 실패)과 비교해, daemon 모드 전환 후(cycle1~7)에는 4대 중 2~3대가 완전 통과하는 사이클이 다수 — `continuous_log.py` 와의 포트 경합이 당일 오전 실패의 주요 원인이었다는 가설이 데이터로 뒷받침됨.
- **남은 산발적 이슈(수정 안 함, 계속 관찰 대상)**: TC006/TC039(여러 DUT에서 반복, 완전 랜덤), TC034(기존 조건부 미발생), TC041(기존 baseline), ACC Remove/SHUTDOWN/BOOT/Loader Start 액션 내부 신호의 산발적 지연·누락(여러 TC에 귀속되어 나타남, CP2108 공유 하드웨어 노이즈로 추정하는 기존 결론 유지).
- **신규로 패턴화된 관찰(다음 세션 조사 후보)**: vmc8pro 의 ACC_CYCLE/SOFT_CYCLE 내부 BOOT 300s 미달이 3사이클 연속(cycle5/6/7) — 위 Cycle 7 항목 참고.
- state.json `phase`를 `idle`로, `end_date`(09:00) 도래로 새 사이클 시작 안 함. 상세 로그/summary 는 각 `C:\Users\HW-RACK\Desktop\log\<DUT>\2026-10-06-16시05분24초` ~ `2026-10-07-06시34분48초` 사이 폴더들.

## 루프 종료 후 추가 조사: vmc8pro BOOT 지연 원인 확정 + 교차 확인 로직 추가 (2026-10-07)
- cycle5(TC017)/cycle6(TC010)/cycle7(TC113) 세 run 각각의 uart.log를 `Loader Start` 전후로 직접 대조한 결과, **3건 모두 완전히 동일한 패턴**: ACC Remove→SHUTDOWN→Loader Start까지는 평소와 같은 속도로 진행되고, 그 뒤 다른 모든 정상 사이클은 44~47초 만에 `(LogWriter) BOOT`가 찍히는데 이 3건만 그 로그가 통째로 없이 바로 다음 사이클의 ACC Remove(약 330~360초 뒤, 즉 boot_timeout_s 300s를 다 쓴 뒤의 폴링 종료 시점과 일치)로 넘어감. **결론: 재부팅 자체는 매번 정상 속도로 완료됐고, `(LogWriter) BOOT` 로그 한 줄만 간헐적으로 캡처가 안 된 것** — "장비가 느려서"가 아니므로 `boot_timeout_s`를 더 올려도 의미 없음 확정(가설 (a) 기각, (b) 확정).
- vmc8pro에서만 3연속 재현된 이유는 특정 못함(3회로는 "vmc8pro 전용 결함"이라 단정하기엔 이름 — 계속 관찰 필요).
- **사용자 승인 하에 수정**: `harness/dut.py`의 `acc_cycle()` — `wait_log(boot_done_pattern, boot_timeout_s)`가 `DutTimeout`을 내면, 기존 ACC Remove/SHUTDOWN 교차 확인과 같은 철학으로 `ensure_login()`을 시도해 실제 셸 응답이 오는지 확인. 응답이 오면(= 장비가 실제로는 정상 재부팅됨) BOOT 로그 누락으로 보고 경고만 남기고 통과, 응답이 없으면(`ensure_login()`이 자체적으로 `InfraError`를 던짐) 진짜 부팅 실패로 그대로 전파.
- **`soft_cycle()`에는 같은 교차 확인을 추가하지 않음** — 지금까지 재현된 3건이 전부 `ACC_CYCLE` 액션 경로였고(TC017/TC010/TC113 전부 STEP0 ACTION=ACC_CYCLE), `soft_cycle()` 쪽 BOOT 미검출로 인한 실패 사례는 아직 관찰된 적 없음. 같은 구조적 리스크(BOOT 로그 캡처 누락)가 이론상 거기도 있을 수 있으니, `soft_cycle()`에서 같은 증상이 실제로 재현되면 그때 동일 패턴 추가할 것.
- `python -c "import harness.dut"` 문법 검증 완료. **이 수정은 live 모드에서만 타는 코드 경로라 오프라인 재생으로 검증 불가** — 다음 실제 실행(루프 재개든 수동 실행이든)에서 vmc8pro의 BOOT 미검출이 "경고 + 통과"로 바뀌는지, 그리고 실제로 로그인도 안 되는(= 진짜 고장) 경우를 놓치지 않고 InfraError로 올라가는지 확인 필요.

## 2026-10-13 FOTA 이후 XVM508 장비오류 급증 분석 + wait_log() 구조적 버그 수정
- 배경: 10/13 09:00경 4대 전부 FW 업데이트(FOTA로 추정: crx3212/trx3208/vmc8pro `f55c0c_261006`→`bfce8b_261008`, xvm508 `3a60fa_260929_1`→`5caa36_261012`). 그 직후 전체 실행 2회(09:09, 11:53) 모두 **xvm508에서만 SOFT_CYCLE 관련 장비오류가 매회 4건씩** 발생(TC003/013/019 등, 전부 "SHUTDOWN 90s 미검출"→InfraError).
- **근본 원인 확정(FW 버그 아님, 하니스 구조적 버그): `harness/dut.py`의 `wait_log()`가 `action_buf`를 먼저 재확인하지 않음.** `acc_cycle()`/`soft_cycle()`은 SHUTDOWN→terminated→BOOT 순서로 `wait_log()`를 연달아 호출하는데, 예를 들어 'terminated' 30초 대기 창 안에 BOOT 로그가 먼저 지나가버리면 그 줄은 `action_buf`에 쌓이기만 하고, 바로 다음 BOOT 대기(300초)는 `next_line()`으로 "새로 들어오는 줄"만 보기 때문에 이미 지나간 BOOT을 영영 못 찾고 타임아웃을 전부 소진함.
  - **실측 증거 (xvm508, 2026-10-13-09시08분57초 run, TC013)**: `09:41:31~09:42:01` terminated 30초 대기 창 안인 `09:42:00.095`에 정확히 `(LogWriter) BOOT`가 찍혔는데, 그 직후 시작된 BOOT 300초 대기가 이미 지나간 그 줄을 못 찾고 `09:47:01`까지 전부 소진 → InfraError.
  - `verdict.py`의 TC 판정 로직(`_await_one`)은 이미 `action_buf`를 먼저 훑는 방식이라 이 문제가 없었음 — `acc_cycle`/`soft_cycle` 내부 전용인 `wait_log()`만 그 보호가 빠져 있었던 것.
- **수정 1 (근본 수정)**: `wait_log()` 시작 시 `action_buf`에 이미 쌓인 줄들을 먼저 스캔하도록 추가. 유닛 테스트(가짜 소스로 action_buf 선매칭/스트림 매칭/완전 미검출 3가지 시나리오) 통과 확인.
- **수정 2**: `soft_cycle()`에도 `acc_cycle()`과 동일한 BOOT 미검출 시 `ensure_login()` 교차 확인 추가 — vmc8pro TC004(SOFT_CYCLE 경로, 9/13 09:09 실행에서 "BOOT 300s 미검출"로 실패)가 `acc_cycle()`에만 넣었던 지난 수정의 사각지대였음.
- 두 수정 다 `python -c "import harness.dut"` 문법 검증 완료. 수정 1은 유닛 테스트로 로직 검증 완료, 수정 2는 수정 1과 마찬가지로 live 모드 전용이라 실제 장비 재현 검증은 다음 실행에서 확인 필요.
- **TC003(같은 run)은 이 가설만으로 설명 안 됨**: BOOT(09:15:33.115)이 이론상 "BOOT 대기 창" 시작 이후에 있어서 타이밍상 action_buf 문제가 아닐 수 있음 — daemon 로그 소스의 실시간성 지연 등 다른 요인이 섞여 있을 가능성, 완전히 해소됐는지는 다음 실행으로 재확인.

## 2026-11-20 완료건 백필: 신규 TC223 (종료·부팅 크래시 회귀 감시)
- 백업: `spec_v2.xlsx.bak_20261120`
- 대상 선정: Jira 완료 Bug 222건(CRX3212/VMC8Pro, TRX, XVM) 중 spec에 키가 없는 51건을 분류. 결과는 `Desktop\새 폴더\backfill\crx_done_classification.xlsx` (TC 추가 4 / 이미 커버 3 / 수동·불가 33 / FOTA·FW 제외 9 / 빌드 이슈 2). 수동·불가 33건은 spec에 blocked 행으로 넣지 않음.
- TC223 (PRODUCT=`*`, TAG=`regression,jira`), 이슈 CRX3212-516/522(SEGV), CRX3212-517(종료 시 스레드 미종료), XVM-185(Adas Init failed). ACC_CYCLE마다 수 분이 들어서 이슈별 3개 대신 1개로 묶음. 어떤 문구에 걸렸는지는 ABSENT 위반 메시지로 구분됨.
  - STEP0 ACTION ACC_CYCLE / STEP1 CHECK `(LogWriter) BOOT` 300s / STEP2 CHECK encode 상태 로그 180s(PREV_STEP) - ADAS 초기화(BOOT 후 3.8~13.0s)까지 ABSENT 구간에 넣기 위한 것
  - STEP3~6 ABSENT: `SEGV: pid is`, `Terminate Timeout`, `any thread is not ternminated`(FW 원문 오타), `Adas Init failed`
- 근거: FW `crx_1.3.x` `app/src/dvrapp/main.c` - `signal_sigsegv()`는 SIGSEGV에만 등록(SIGTERM은 `break by SIG_TERM`), 종료 루프는 스레드별 `@@ <이름>Thread Terminate Timeout` 후 `any thread is not ternminated... exit(-1)`. `ADASThread.cpp` - 실패 `Adas Init failed!!! %d`, 성공 `@@@ ADAS Init() time`. crx3212는 ADAS 없음(부팅 633회 중 ADAS Init 0건)이라 성공 줄 CHECK 대신 실패 줄 ABSENT로 설계.
- 오탐 확인: 상시 로그 11/13~11/20(4대, 부팅·종료 약 1,900회)에서 SEGV/Adas Init failed 0건. Terminate Timeout/not ternminated는 trx3208 11/13 16:34, 16:40 2건뿐(셸 reboot + Wi-Fi 설정 변경 직후, `NetworkThread Terminate Timeout` - 실제 결함 재현으로 봄).
- 오프라인 검증(pytest 미사용, `verdict.run_tc`에 실제 로그 구간을 가짜 DUT로 주입): 4대 정상 사이클 PASS, 종료 중 SEGV 주입 FAIL, BOOT 뒤 Adas Init failed 주입 FAIL, trx3208 11/13 실제 구간 FAIL(Terminate Timeout + not ternminated 지목). `harness.spec.load()` 재검증 완료(TC 217개).
- live 실행은 안 함: RC10 ON/OFF 수집과 CRX3212-281 시험이 진행 중이라 끝난 뒤 실행할 것.

## 2026-11-23 로그 파서: 커널 printk 끼어듦 복원 (KmsgSplicer)
- 배경: 11/23 전체 실행에서 TC039 step2(`(ExtProbe) DISK_Partition INFO : find /dev/mmcblk0p1`)가 trx3208/vmc8pro/crx3212 3대 모두 600s 미검출. 장비는 정상 마운트됨(나머지 7스텝 PASS).
- 원인: 커널 printk가 앱 로그 한 줄 중간에 끼어들어 줄이 쪼개짐. ACC 차단 반복으로 SD가 dirty라 마운트 순간 `FAT-fs ... not properly unmounted` 경고가 정확히 그 줄에 끼는 경우가 많음.
  - `dvr: (ExtProbe) DISK_Partition INF[   33.055449] FAT-fs (mmcblk0p1): ...` + 다음 줄 `O : find /dev/mmcblk0p1`(출처 태그 없음)
  - 커널 줄이 하나 더 끼는 변형도 있음: `DISK_Pa[   31.924474]` / `[   31.924474] ## Apply Video_1 57 (0ms) ##` / `rtition INFO : find ...`
  - 빈도: 오늘 부팅 기준 DISK_Partition 줄 trx3208 2/43, vmc8pro 6/38 깨짐. 이 줄 말고도 부팅 1회당 앱 로그 약 100줄이 같은 식으로 쪼개짐(crx3212 연속 로그 기준 7,134건) - 다른 TC의 간헐적 미검출에도 섞여 있었을 가능성 있음.
- 수정: `harness/logsource.py`에 `KmsgSplicer` 추가, `DaemonLogSource`/`FileLogSource`의 판정용 줄에 적용. 줄 중간(맨 앞 아님)에서 `[  NN.NNNNNN] `을 보면 커널 메시지는 별도 줄로 떼고, 앞부분(head)은 보류했다가 다음 줄이 출처 태그·커널 타임스탬프 없는 줄이면 이어 붙임. 커널 줄이 끼면 최대 3줄까지 보류 유지. daemon 모드는 한 번에 읽은 묶음이 끝나면 보류분을 그대로 내보냄(뒷부분이 다음 폴링으로 넘어가면 기존 동작과 동일).
  - 원본 uart.log(연속 로그, 실행 폴더 사본)는 그대로. `SerialLogSource`(--source direct)에는 미적용.
  - 다른 스레드 출력끼리 섞이는 경우(`(LogWriter) FW_VERSIdvr: (micom) AlarmOut(1, 0)`, crx3212 TC002)는 뒷부분이 사라져서 복원 불가 - 이건 대상 아님.
- 검증(pytest 미사용):
  - 4대 연속 로그 재생: 부팅 수 대비 DISK_Partition 줄 trx3208 59→62/62, vmc8pro 47→57/57, crx3212 49→69(부팅 68, 전 부팅 커버), xvm508 43→46/46. 줄 중간 커널 타임스탬프 잔존 0건.
  - 이어 붙인 줄 무작위 샘플 확인: 원래 한 줄짜리 앱 로그로 복원됨.
  - `verdict.run_tc`에 11/23 실패 구간(TC 시작~+600s, 부팅 1회)을 가짜 DUT로 주입: 수정 전 3대 FAIL → 수정 후 3대 PASS(step2 매칭 줄 `dvr: (ExtProbe) DISK_Partition INFO : find /dev/mmcblk0p1`).
- live 미검증: 다음 전체 실행에서 확인.

## 2026-11-23 spec 수정: TC002 판정 보강, TC124/TC170 자동화
- 백업: `spec_v2.xlsx.bak_20261123`
- TC002: MATCH=REGEX, VALUE `\(LogWriter\) FW_VERSION|RecorderFWVersion :`, CAPTURE `fw_version:(?:FW_VERSION\s+|RecorderFWVersion : [^-]+-)([^(\s]+)`. FW_VERSION 줄이 다른 스레드 출력과 섞여 깨지는 경우(crx3212 11/23 `(LogWriter) FW_VERSIdvr: (micom) AlarmOut(1, 0)`, 뒷부분 유실이라 KmsgSplicer로 복원 불가) 대비. dms4 `RecorderFWVersion`은 4대 모두 부팅마다 출력. 오프라인: 11/23 crx3212 실패 구간 기존 FAIL -> 수정 PASS, 두 형식 모두 버전 문자열만 추출 확인.
- TC124(TRX-10, `*`): ACC_CYCLE / CHECK BOOT / CHECK `(encode) ====== Encoding Handle Status for 60 seconds`(PREV_STEP 180) / SHELL_CHECK `wc -c < /mnt/log/system.log::640064` / SHELL_CHECK `find /mnt/log -name system.log -mmin -3::system.log` / ABSENT `size is not matching`.
  - 640064는 4대 장비 셸 실측 일치. system.log는 부팅 후 36~65s에 BOOT 기록으로 갱신(실측), busybox find -mmin 지원 확인.
  - WAIT 액션은 쓰지 않음: verdict는 CHECK가 읽은 줄만 ABSENT 검사하므로 WAIT 동안 쌓인 로그는 검사 밖이 됨(TC223과 같은 이유로 Encoding Handle Status CHECK로 구간 확보).
  - 오프라인(SHELL_CHECK 제외): 4대 13:12 부팅 구간 PASS, size mismatch 줄 주입 시 FAIL.
- TC170(XVM-52, PRODUCT=XVM): ACC_CYCLE / CHECK REGEX `Memory: \d+K/670720K available` / CHECK BOOT. XVM-52 수정은 메모리 454MB->656MB(b40bbac3)이고 메시지 자체는 정상 장비에서도 나옴(연속 로그 xvm508 1,386건, 6.9일 무재부팅) - ABSENT 금지. 오프라인 PASS.
  - xvm508 RC2.A6는 ACC OFF 시 86%가 POWER OFF SYNC에서 60초 대기 후 강제 차단(dms4 uploader 미종료)되어 ACC_CYCLE 자극 단계(dvr_app is terminated 40s)에서 실패할 수 있음 - TC 문제 아님.
- TC210은 변경 없음: CRX3212-519(RC7 수정, QC 수정 후 0건) 회귀 감시라 XVM-52와 별개. trx3208 RC10에서 11/23 13:12 2건(SD 고부하 직후) 관찰 - 추적 필요.
- TC079는 설계안만 넣고 BLOCKED 유지: WAIT 구간 ABSENT 미검사로 diff:3000 주입 시험이 PASS. IP 카메라 연결 상태 확인 후 재설계.
- 철회: xvm508 shutdown_pattern 변경안(`[POWER OFF] disk write threads terminate ready` 추가). RC2.A6 종료 멈춤을 가리게 됨.

## 2026-11-23 PDU 주소 8765 -> 8767
- PC 재부팅 후 전체 실행에서 4대 전 TC가 setup ERROR(`PDU 서버 응답 없음 (http://127.0.0.1:8765/mcp/PDU)`). CoTermPowerMon.exe는 PC에 없고, PDU(COM96) 제어는 CoTerm 본체(`Desktop\CoTerm_test_psj\CoTerm_psj_20261006.exe`, CoTerm.ini `[MCP] PORT=8767`)의 `/mcp/PDU`로 제공됨(tools: power_status/pdu_open/pdu_close/pdu_set/pdu_all).
- `config/duts.yaml` pdu.url -> `http://127.0.0.1:8767/mcp/PDU` (백업 `duts.yaml.bak_20261123`), `harness/pdu.py` DEFAULT_URL(CLI 기본값)도 동일하게 변경. `python -m harness.pdu`로 상태 조회 정상(CH5~8 ON, 허용) 확인. 채널 조작은 안 함.

## 2026-11-23 spec TYPE=SETTING (설정 변경 + 원복) 추가, TC089 파일럿
- 목적: setting.ini 값을 TC 동안만 바꿔 FPS·해상도·이벤트 같은 설정 의존 TC를 자동화. 설정 사양서 기반 재조사 결과는 `automation/setting_survey_20261123/result_1~4.md`.
- 시트 형식: TYPE `SETTING`, VALUE `KEY=VALUE` 또는 `[SECTION]KEY=VALUE`. 형식 오류나 소리 관련 키(SOUND/SPEAKER/VOLUME/BEEP/BUZZ) 0 아닌 값은 그 TC만 BLOCKED 처리(시트 전체는 안 막음).
- 동작(`harness/dut.py` UartDut.apply_settings/restore_settings/recover_leftover_settings, `harness/verdict.py` run_tc 래퍼):
  - 적용: `/mnt/user0/config/setting.ini` -> `/mnt/user0/setting.ini.harness_bak` 백업(md5 기록) -> awk로 키 변경(CRLF 보존, 섹션 지정 가능, 키가 정확히 1개일 때만) -> 값 확인 -> 셸 reboot -> 'Config Detected' 경로가 고친 파일인지 확인 -> BOOT·로그인 -> 값 재확인.
  - 원복: TC 통과/실패/예외와 무관하게 백업 복사 -> md5 대조 -> 백업 삭제 -> 셸 reboot. md5가 안 맞으면 백업을 남기고 InfraError.
  - 세션 시작(conftest dut fixture, live·관찰 모드 아님) 때 백업이 남아 있으면 먼저 원복. 실패 시 그 DUT 실행 중단.
  - 셸 reboot를 쓰는 이유: 앱이 SIGKILL로 바로 죽어 정상 종료 때 메모리 설정을 파일에 다시 쓸 틈이 없음. ACC_CYCLE은 xvm508 RC2.A6 종료 멈춤에도 걸림.
  - 적용 재부팅 중 부팅 로그는 판정에 안 들어감. 부팅 로그로 판정하려면 ACTION으로 한 번 더 재부팅해야 함.
  - 오프라인 재생·관찰 모드는 적용 안 함(이벤트 `setting phase=skipped`).
  - 적용 실패는 `SettingError` -> "설정 적용 실패 (원복함)"으로 FAIL(인프라 아님).
- 설정 파일 경로: 4대 모두 부팅 로그 `(dvr_app) NAND Config Detected. /mnt/user0/config/setting.ini`로 확인. `/mnt/user0/setting.ini`가 아님(사람이 만든 백업 `setting.ini.bak_*`만 /mnt/user0에 있음).
- 검증: 가짜 셸 흐름 시험 15항목 통과(적용·원복 후 원본 동일, 없는 키, 2번째 키 실패 시 1번째도 원복, 본문 예외 시 원복 후 예외 전파, 남은 백업 복구, 다른 설정 파일 감지). 기존 spec 로드 결과 변화 없음(TC089 제외). 장비 위 awk 실행은 미검증.
- spec(백업 `spec_v2.xlsx.bak_20261123_setting`): TC089(CRX3212-247 D1 704x480) 파일럿, PRODUCT=CRX.
  - SETTING `[RECORD]CH7_RESOLUTION=3`(D1) / CHECK REGEX `\(encode\)\s+7:\s+N\s+\d+\s+\([^)]*\)\s+720\s+480\s` 150s / ABSENT REGEX 같은 형식 `704 480`.
  - CH7 선택: 11/23 서버 설정 후 crx3212 BSD cam3~6, ADAS cam0, DSM cam1. 조사 때 고른 CH6은 지금 BSD 채널.
  - 720 480 실값은 미확인(랙에 D1 이력 없음). 첫 실행 결과로 확정.
- LEGEND 시트: TYPE/VALUE 설명 보강, SETTING 행 추가.

## 2026-11-25 SETTING 실기 확인 후 spec 수정: TC089/TC004/TC013/TC041/TC123
- 11/24 15:19 전체 실행(crx3212)에서 SETTING 실기 동작 확인: TC089 `CH7_RESOLUTION` 6->3 적용, 재부팅 후 반영, 종료 후 원복(events.jsonl setting apply_start/applied/restored).
- 코드: `apply_settings`가 모든 키가 이미 원하는 값이면 백업·재부팅 없이 빈 목록 반환, `run_tc`는 `setting phase=unchanged` 남기고 바로 판정. 같은 SETTING 행을 여러 제품이 공유할 때 원래 그 값인 장비는 시간이 안 늘어남. 가짜 셸 흐름 시험 16항목 통과.
- spec(백업 `spec_v2.xlsx.bak_20261125`):
  - TC089: 기대값 720 480 -> 704 480, ABSENT 행 삭제. D1은 704x480 인코딩이 사양(사용자 확인). 근거 NvtAgent.cpp:631 codec 제약(폭 32 정렬), 실측 `align violation: 720x480` -> `aligned resolution: 704x480`.
  - TC004/TC013/TC041: SETTING `DUAL_RECORD_TYPE=1`, `MAIN_STORAGE_TYPE=0` 추가. crx3212가 11/23 서버 설정(의도된 변경)으로 SD 녹화를 안 해서 3회 연속 실패하던 것. 서버 설정 전 값은 11/23 17:05 diff 출력(연속 로그)에서 확인. `CH*_RECORD_TYPE`(1->4)은 안 건드림 - 부족하면 추가. 다른 제품에 키가 없으면 "설정 적용 실패"로 드러남(미확인).
  - TC123(TRX-9): 재정의(사용자 결정). `=1` 확인 -> 키가 새 이름으로 actual_setting.ini에 있는지(값 무관, REGEX `(?m)^1\s*$`) + `TRUCK_REMOCON` 잔존 0건. 값 적용 동작은 이 TC로 확인 안 됨.
- xvm508 종료 멈춤 7건(TC003/007/008/009/010/011/028, 11/24 3회 실행 모두 재현)은 FW 결함 후보라 TC 변경 없음. Jira 초안은 보류(사용자).
- live 미검증: 다음 전체 실행에서 확인.

## 2026-11-25 TC224 추가: FW 결함 대시보드 기반 오류 메시지 회귀 감시
- 출처: 사용자의 "FW 결함 대시보드" 아티팩트(Jira 스냅샷 262건 + 놓친 결함 분석 11/21, 4제품 128건). spec에 없는 키 99건을 제목 기준 1차 분류. Jira 본문은 커넥터가 끊겨 못 봄.
- TC224(`*`, 백업 `spec_v2.xlsx.bak_20261125_tc224`): ACC_CYCLE / CHECK BOOT 300 / CHECK Encoding Handle Status 180(PREV_STEP) / ABSENT 12개.
  - `return code(134)`(CRX3212-152, TRX-121), `mcu_read failed`(CRX3212-259/543/617), `thread hang! system reboot`(XVM-184), `mBsd is NULL`(CRX3212-297), `hd_videocap_pull_out_buf fail`(CRX3212-163), `USR_PROC_RECV_DATA_CAPTURE`(XVM-188), `POWER LOSS`(CRX3212-541), `cannot make directory : /mnt/sata0`(TRX-154, XVM-194), `(LogWriter) (WRITE|READ) FAIL`(TRX-126), `STACK DUMP ... name is net_dms4`(CRX3212-246), `Kernel panic`(TRX-88, CRX3212-523), `BUFFER FULL`(CRX3212-187).
  - 문구는 FW 소스 확인(micom.c:342, Timer.cpp:128, init.d/driverec:159 등).
  - 뺀 문구: `fail to micom_write`(매 부팅 `WD:120.. retry:1` 정상 출력, 4대 5일 2,586건), `write failed!!`(i2c 0x44/0x45 상시), 일반 `STACK DUMP`(SOFT_CYCLE killall 때 dvr_app 덤프 + return code(1)).
- 검증(pytest 미사용): 11/24~11/25 실행 4회 로그(부팅 300회+)에서 12개 문구 0건(예외: crx3212 11/24 16:24 POWER LOSS 1건 = TC089 원복 셸 reboot 직후, 하네스가 만든 것). 60초 이상 유지된 ACC 사이클 구간 재생 trx/vmc/crx PASS, 문구 12개 각각 주입 시 전부 FAIL. xvm508은 고른 구간에 상태 로그가 180초 안에 없어 재생 FAIL(구간 선택 문제, live 확인 필요).
- 연속 로그에서 본 과거 발생(참고): crx3212 11/13 `Kernel panic - not syncing: Attempted to kill init`(uptime 198s) 1건, trx3208 11/13 `thread hang! system reboot` + WATCHDOG 1회, crx3212 11/13 `/mnt/sata0/log` 생성 실패 1건, crx3212 `pull_out_buf fail` 11/13·11/20.

## 2026-11-25 Jira 재연결 후 보강: TC224 보강, TC225 추가
- Jira 본문 확인: CRX3212-247 종결 댓글 "NT98336 encoder는 32 배수만 가능해 720 대신 704로 encoding" -> TC089 기대값 704 480 근거 확정. XVM-103은 "수정 없이 정상 동작"으로 종결(CRX3212-241과 동일 건, 새 TC 불필요). CRX3212-256은 본체 메뉴 조작 필요라 랙 불가.
- 8/27 이후 등록 버그(CRX3212/TRX/XVM) 91건 조회, spec에 없는 65건 검토. 백업 `spec_v2.xlsx.bak_20261125_tc225`.
- TC224: TRX-168/TRX-169/XVM-263 키 추가, ABSENT `@@@@@@ usage warning`, `Write Error Occure` 추가(총 14개). 5일치 로그 건수: usage warning은 xvm508 11/13 6건뿐, Write Error Occure 0건. 재생 결과 변화 없음(trx/vmc/crx PASS).
- TC225(TRX, regression_watch): ACC_CYCLE / CHECK REGEX `RecorderModel\s*:\s*TRX3208\(17\)` 180s, FAIL `RecorderModel : UNKNOWN`. TRX-170(Backlog). 랙 trx3208 5일치 로그 UNKNOWN(17) 765회 / TRX3208(17) 1회로 현재 재현 중이라 실패가 평상시(xfail strict). 11/24 로그 재생 FAIL 확인. RecorderModel 줄은 uptime 47~56s에 출력.
- 보류 후보: XVM-223(부팅 직후 I프레임 과다, PROCESS, MR 225 미머지). 부팅 후 첫 Encoding Handle Status의 ch0 I수 분포(11/20~25): xvm508 59~65(62 이상 21/36), trx 58~61, vmc 59~62, crx 58~62, 이후 구간은 4대 모두 60±1. 간접 지표(mdt 파서 아님)라 임계값 사용자 확인 후 추가. TRX-167(부팅 5분)은 ACC_CYCLE boot_timeout 300s로 일부만 걸림.
- 관찰: xvm508이 `RecorderModel : CRX3212(8)`로 출력(277회). 사양인지 미확인.

## 2026-11-25 TC226 추가(XVM-223 추이 수집), xvm508 RecorderModel 확인
- TC226(`*`, tag trend, 백업 `spec_v2.xlsx.bak_20261125_tc226`): ACC_CYCLE / CHECK BOOT / CHECK REGEX `\(encode\)\s+0:\s+N\s+\d+\s+\(\s*[\d.]+,\s+\d+\)` 180s(PREV_STEP), CAPTURE `rec_i_first`. 사용자 결정 "장기간 확인" -> 임계값 판정 없이 부팅 후 첫 인코딩 상태의 Rec Ch 0 I프레임 수만 기록(항상 통과). runs.db captures(key=rec_i_first). 11/24 로그 재생: trx 60, vmc 59, crx 59 기록 확인.
- xvm508 `RecorderModel : CRX3212(8)` 재확인: 연속 로그의 4개 FW(13264_26.10.23, 55dc8e_261118, 2e8a59_261120, 1.1.0.RC2.A6) 전부 279회 모두 CRX3212(8). 원인은 코드: xvm508_1.1.x `app/src/net_dms4/uploader.cpp:5529` 가 `#if defined(_CRX3212_) req.Recorderinfo.RecorderModel = DEVMODEM_CRX3212;` 로 고정. crx_1.3.x 는 `(DEVICE_MODEL)mDeviceModel`(uploader.cpp:5630)이라 crx3212=CRX3212(8), vmc8pro=VMC8PRO(18), trx3208=UNKNOWN(17)(TRX-170, 1.1.0만 TRX3208(17)). 관련 Jira는 TRX-170뿐, xvm508 건은 미등록. 사양 여부는 미확인.

## 2026-11-25 08:40 실행 결과 확인, TC121/TC125/TC155 자동화
- 08:40 실행(10:22 종료)은 11/23 시트로 돌았음(TC089 기대값 720, TC123 구 정의, TC224~226 없음). 그래서 11/25 변경분은 이 실행으로 검증 안 됨.
- 결과: vmc8pro 36 통과/0 실패, crx3212 실패 1(TC089 = 수정 전 기대값 720), trx3208 실패 1(TC123 = 수정 전 정의) + 장비오류 1(TC006), xvm508 실패 19 + 장비오류 1(TC036).
- xvm508 실패 19건 전부 `자극 실패: (LogWriter) SHUTDOWN 150s 미검출` = 종료 멈춤(POWER OFF SYNC 60초 후 강제 차단). 11/24 15시 실행 7건 -> 19건. TC 본 검사까지 못 가서 xvm508 판정이 절반 넘게 가려짐.
- 장비오류 2건(xvm508 TC036 09:32:31, trx3208 TC006 08:48:56): PDU OFF 명령 뒤 되읽기는 통과했는데 장비 로그에 `ACC Remove` 가 없고 로그가 끊김 없이 계속 나옴. 다음 TC 의 ACC OFF(약 205~228초 뒤)에서야 `ACC Remove` 출력. 두 건 다 부팅 후 50~55초 시점. 원인 미확인(릴레이/배선/MICOM 중 어느 쪽인지 로그로는 구분 안 됨).
- SETTING 실기 2회째 확인: crx3212 TC089 CH7_RESOLUTION 6->3 적용, 704 480 출력, 원복.
- crx3212 TC004/013/041 은 구 시트(SETTING 행 없음)로도 통과 -> 현재 장비 설정이 이미 SD 녹화 상태로 보임. 새 SETTING 행은 값이 같으면 건너뜀.
- 자동화(백업 `spec_v2.xlsx.bak_20261125_tc125`, BLOCKED 175 -> 172):
  - TC125(TRX, TRX-11): ACC_CYCLE / CHECK `(IntMaintenance) @@@ recovery result` 300s(FAIL `Maintenance Timeout`) / CHECK `(LogWriter) BOOT` 90s(PREV_STEP) / ABSENT `Maintenance Timeout`. 11/25 로그: trx3208 38/38, vmc8pro 37/37 부팅에서 출력(가동 34~42초), 약 8초 뒤 BOOT. xvm508 은 `@@@` 없는 형식, crx3212 는 미출력이라 TRX 전용.
  - TC121(TRX, TRX-7, SETTING): `NET_EVENT_SP_REMOCON_IGNORE_TIME=660`(범위 0~600 밖) -> SHELL_CHECK actual_setting.ini 에 `=60`(기본값). 근거 Setup.cpp:1436. 미확인: setting.ini 에 키 존재, actual_setting.ini 에 보정값 반영.
  - TC155(TRX, TRX-127, SETTING): `NET_EVENT_PRE_MOTION0/ALARM7/SIGNAL3=0` -> SHELL_CHECK actual_setting.ini 각 `=0`. 근거 MR109(키 이름 변경). 미확인: setting.ini 에 세 키 존재.
  - 키가 없으면 SETTING 이 아무것도 안 바꾸고 "설정 적용 실패"로 끝남.
- 안 넣은 것: TC126(TRX-14)은 TC224 ABSENT(WRITE/READ FAIL, BUFFER FULL)와 겹침. `Record[INT] Status Change : [ON]` 은 커널 메시지가 같은 시점에 끼어 줄이 잘림(trx 4/38, vmc 2/37 부팅) -> CHECK 문구로 쓰면 오검출. TC146(TRX-89 `iaddr:0x44 write failed!!`)은 vmc8pro 11/25 에 24줄 재현 중, 종결된 결함이라 사용자 판단 대기. TC077/153/172/186/202(BSD ALARMOUT·ALARMIN 범위)는 원 결함이 메뉴->config 변환이라 setting.ini 직접 수정으로는 검증 의미 없음(10/06 결정 유지). TC117/201(version.ini)은 장비에 파일이 있는지 미확인.
- TC146(`*`, TRX-89) 자동화(사용자 결정, 백업 `spec_v2.xlsx.bak_20261125_tc146`, BLOCKED 171): ACC_CYCLE / CHECK `(LogWriter) BOOT` 300s / ABSENT `iaddr:0x44 write failed!!`. 11/25 08:40 실행에서 vmc8pro 37사이클 중 1사이클(09:16, 24줄) 재현, 나머지 3대 0건. 간헐이라 실패하면 실제 재현.
- 재생 검증(pytest 미사용, 11/25 로그): TC125 trx3208 3사이클 PASS, `Maintenance Timeout` 주입 시 FAIL. TC146 vmc8pro 재현 사이클 FAIL, 정상 2사이클 PASS, trx3208 PASS.

## 2026-11-25 종료 멈춤이 다른 TC 를 가리지 않게 변경 (사용자 승인)

백업: `automation/backups/shutdown_hang_20261125/`(dut.py, verdict.py, report.py), `spec_v2.xlsx.bak_20261125_tc227`

- 문제: xvm508 은 ACC OFF 후 `(LogWriter) SHUTDOWN` 없이 강제 차단되는 경우가 많아(11/25 08:40 실행 19건) ACC_CYCLE 이 "자극 실패"로 끝나고 TC 본 검사가 실행되지 않았음.
- `harness/dut.py` `acc_cycle()`: `ACC Remove` 는 나왔는데 SHUTDOWN 이 시간 안에 안 나오면 종료 멈춤으로 기록하고, 앱 종료·전원 차단 로그 대기를 건너뛰어 ACC ON -> Loader Start -> BOOT -> 로그인까지 진행. `dut.shutdown_strict=True` 일 때만 기존처럼 DutTimeout. `ACC Remove` 도 없으면 InfraError(변경 없음). 장비가 실제로 안 꺼졌으면 Loader Start 대기에서 실패함.
- `acc_cycle()` 의 대기는 이번 사이클에서 나온 줄만 봄(`wait_log(after_t=)`). 한 TC 에 ACC_CYCLE 이 둘이면 앞 사이클 줄이 버퍼에 남아 둘째가 기다리지 않고 통과하던 구조였음(기존 TC 에는 해당 없음).
- `harness/verdict.py`: TC 의 TAG 에 `shutdown_strict` 가 있으면 자극 동안 strict 를 켬. 사이클마다 `acc_cycle` 이벤트(hang, ok)를 events.jsonl 에 남김.
- `harness/report.py`: summary.txt 에 `종료 멈춤 N회 / ACC 사이클 M회` 와 해당 TC 목록, detail_report.md 의 TC 항목에 멈춤 횟수.
- spec TC227(`*`, TAG `power,shutdown_strict`) 추가, 221 TC: ACC_CYCLE 2회(둘째가 부팅 직후 ACC OFF) / CHECK `(LogWriter) BOOT` 300s. 어느 사이클이든 멈추면 자극 실패. xvm508 RC2.A6 에서는 실패가 예상됨.
- 검증: 가짜 장비 시험(정상 / 멈춤 일반 / 멈춤 strict / ACC Remove 없음 / 2회 연속)만 통과. 실장비 미검증.
- 남는 것: 멈춤 1회당 150초 대기는 그대로. 강제 차단 뒤 부팅에서 `POWER LOSS` 등이 나오면 TC224 같은 TC 는 계속 실패할 수 있음(미확인). SETTING 재부팅은 셸 reboot 라 영향 없음.

## 2026-11-25 불가·중복 TC 를 SPEC 에서 분리 (사용자 승인)

백업: `spec_v2.xlsx.bak_20261125_split`

- 막힌 171개 중 불가 112개, 중복 6개(TC070/106/108/135/145/181)를 새 시트 `NOT_AUTOMATABLE` 로 옮김(118행). 행은 그대로 보존하고 마지막 열 `제외 판정 (2026-11-25)` 에 판정을 적음. 로더는 `SPEC` 시트만 읽으므로 실행 대상에서 빠짐. TC 번호는 재사용하지 않음.
- 판정 근거: `automation/setting_survey_20261123/result_1~4.md`(130개), 11/23 오전 20개 조사, 기존 "테스트 불가 확정" 11개, RFID/QR 3개. 불가 판정은 Jira 본문·로그 기준이고 건별 재검증은 안 함. 랙 조건(IP 카메라, FW 플래시 금지, 카드 리더)이 바뀌면 다시 꺼낼 것.
- `SPEC` 은 221 -> 103 TC (실행 50, 막힘 53). 실행 50개의 스텝·태그·제품은 변경 없음(백업과 대조).
- 남은 막힘 53개 중 40개의 BLOCKED_BY 를 조사 결과로 갱신: 조건부 26개(IP캠, DMS5 서버 명령, 키 입력 등), 보류 14개(설정으로 가능 판정인데 안 넣은 이유 기재). 장비·자극 없음 13개는 사유 그대로.
- 이어서 남은 막힘 53개도 새 시트 `BACKLOG` 로 옮김(사용자 요청, 백업 `spec_v2.xlsx.bak_20261125_backlog`). `SPEC` 은 실행되는 50 TC 만 남음(막힘 0). 시트 구성: `SPEC` 50 / `BACKLOG` 53(조건이 갖춰지면 넣을 후보, BLOCKED_BY 에 사유) / `NOT_AUTOMATABLE` 118. 후보를 살릴 땐 `BACKLOG` 행을 `SPEC` 으로 옮기고 BLOCKED_BY 를 비울 것.

## 2026-11-25 13:09 실행 결과 (14:56 종료, 새 spec 50 TC + 종료 멈춤 변경 첫 실기)

- 결과: vmc8pro 40 pass / 0 fail, crx3212 41 / 0, trx3208 43 / 2, xvm508 34 / 8. 장비오류 0. skipped 는 전부 regression_watch 예상 실패(TC030 4대, TC225 trx).
- xvm508 FW 가 오전 1.1.0.RC2.A6 -> `2e8a59_261120` 로 바뀐 상태였음(13:11 부팅 로그).
- 종료 멈춤 변경 동작 확인: xvm508 ACC 36사이클 중 7회 멈춤, 전부 기록 후 본 검사 진행(TC016/018/034/035/036 통과). 멈춤 뒤 부팅에 `POWER LOSS` 0건, TC224 통과.
- TC227 은 xvm508 에서 통과(자기 2사이클은 안 멈춤) -> 멈춤이 확률적이라 TC227 한 번으로는 못 잡음. 판정 수단으로는 summary 의 횟수가 더 정확.
- xvm508 실패 8건:
  - TC026/027/031: 이번 FW 에서 44부팅 전부 `(DSM)`·`(ADAS)` 초기화 로그 0건(오전 38/38). `setVideoAnalysis cam:0(ADAS)/cam:1(DSM)` 줄도 없음. FW 탓인지 설정 탓인지 미확인.
  - TC011(SOFT_CYCLE): killall 후 POWER OFF SYNC 59.7초 -> 강제 재부팅, UNMOUNT/SHUTDOWN 없음. SOFT_CYCLE 경로의 종료 멈춤(ACC 사이클 집계에는 안 잡힘).
  - TC008: `MOUNT(SD)` 는 xvm508/trx3208/vmc8pro 로그에 없고(crx3212 만 44건) 종료 때 `UNMOUNT(SD)` 에 부분 일치해서 통과해 왔음. 이번엔 그 사이클이 멈춰서 UNMOUNT 가 없어 실패. TC 정의 문제(기존).
  - TC004/013/041: xvm508 setting.ini 에 `MAIN_STORAGE_TYPE` 키 없음 -> 11/25 추가한 SETTING 행이 적용 실패. xvm508 은 설정 없이도 44부팅 전부 RECORD ON(SD). TC 정의 문제(11/25 변경분).
- trx3208 실패 2건: TC013 은 셸 명령이 전송 중 깨짐(`/mnt/user0/config` -> `/mnt/useronfig`), 같은 SETTING 의 TC004/041 은 적용·원복 통과. TC121 은 setting.ini 에 `NET_EVENT_SP_REMOCON_IGNORE_TIME` 키 없음.
- 새·수정 TC 실기 통과: TC089(crx, 704 480, 6->3->원복), TC123, TC125, TC146(4대), TC155, TC224(4대), TC226(4대, I프레임 간격 59~60 수집), TC225 예상대로 `UNKNOWN(17)`. crx3212·vmc8pro 의 TC004/013/041 SETTING 은 이미 같은 값이라 건너뜀.
- 사용자 결정 대기: TC008 문구, SETTING 키 없을 때 처리, TC121 처리, 셸 명령 깨짐 재시도, TC227 방식.

## 2026-11-25 13:09 실행 후속 조치 (사용자 승인, 5건)

백업: 코드 `automation/backups/setting_optional_20261125/`, 시트 `spec_v2.xlsx.bak_20261125_recs`

- SETTING 선택 키: VALUE 앞에 `?` 를 붙이면 장비 setting.ini 에 그 키가 없을 때 그 행만 건너뜀(이벤트 `setting` phase `key_missing_skipped`). TC004/013/041 의 `MAIN_STORAGE_TYPE=0` -> `?MAIN_STORAGE_TYPE=0`. `?` 없는 키가 없으면 전과 같이 적용 실패인데, 이제 쓰기 전에 걸러서 백업·재부팅 없이 끝남. (`spec.py` `setting_is_optional`/`optional_settings`, `dut.py` `apply_settings(optional=)`, `verdict.py`, LEGEND 에 설명 추가)
- 셸 명령 깨짐 재시도: 설정 읽기(`_setting_get`)·쓰기(`_setting_set`)가 실패하면 한 번 다시 보냄. 읽기 awk 끝에 `HEND[줄수]` 표시를 찍게 해서 "키 없음"과 "명령이 깨짐"을 구분. 쓰기 rc=3(키가 1개가 아님)은 재시도 안 함.
- TC008 스텝 2: `MOUNT(SD)` -> `(ExtProbe) mount /mnt/mmc0 success`. 13:09 실행 4대 182부팅 전부 `mmcblk0: p1` 뒤에 출력됨(오프라인 집계).
- TC121 -> `BACKLOG` (trx3208 setting.ini 에 키 없음).
- TC227 삭제(멈춤이 확률적이라 2사이클로 못 잡음). 종료 멈춤은 summary 의 "종료 멈춤 N회 / ACC 사이클 M회" 로 봄. `shutdown_strict` 태그 코드는 남겨둠(쓰는 TC 없음).
- 시트: `SPEC` 48 TC(막힘 0) / `BACKLOG` 54 / `NOT_AUTOMATABLE` 118.
- 검증: 가짜 셸 시험(선택 키 건너뛰기, 읽기·쓰기 1회 깨짐 복구, 2회 연속 깨짐 실패) 통과, `spec.load` 확인. 실기 미검증 - 특히 장비 busybox awk 에서 `HEND` 출력, xvm508 에서 `DUAL_RECORD_TYPE` 0->1 이 처음으로 실제 적용되는 점(13:09 에는 다음 키에서 실패해 바로 원복됨).
- 안 한 것: SOFT_CYCLE 경로 종료 멈춤을 집계에 넣는 것.

## 2026-11-25 xvm508 DSM/ADAS TC 제외 (사용자 승인)

백업: `spec_v2.xlsx.bak_20261125_xvm287` (코드 `spec.py` 원본은 `automation/backups/setting_optional_20261125/`)

- 원인 확인: xvm508 `2e8a59_261120` 에서 DSM/ADAS 초기화 로그 0건인 것은 결함이 아님. `xvm508_1.1.x` 커밋 `2566da55`(11/16, "XVM-287 : 1.1.0 ADAS / DSM 강제 OFF (VTG-482)")가 `Setup.cpp` `CheckAiCh()` 에서 `dtadas_enable`/`dsm_enable` 을 0 으로 고정. 커밋 메시지에 "1.2.0 에서 제거 예정 (XVM-291)". 장비 실측도 setting.ini 는 `DSM_ENABLE=1`/`DTADAS_ENABLE=1`, `/tmp/system/actual_setting.ini` 는 둘 다 0.
- `spec.py` `applies_to`: PRODUCT 에 쉼표 목록 허용(`CRX,TRX,VMC`). `*` 와 한 제품 표기는 전과 같음.
- TC026/TC027: PRODUCT `*` -> `CRX,TRX,VMC`. TC031(XVM 전용 ADAS 초기화) -> `BACKLOG`.
- XVM-291 이 들어온 FW 를 올리면 TC026/027 PRODUCT 를 `*` 로, TC031 을 `SPEC` 으로 되돌릴 것.
- 시트: `SPEC` 47 TC / `BACKLOG` 55. 제품별 실행 수 CRX 41, TRX 45, VMC 40, XVM 39.

## 2026-11-25 16:33 실행 결과 (18:01 종료, SPEC 47 TC, 오후 후속 조치 첫 실기)

- 결과: vmc8pro 39 pass / 0 fail, crx3212 39 / 1, trx3208 43 / 0, xvm508 38 / 0. 장비오류 0. skipped 는 regression_watch 예상 실패(TC030 4대, TC225 trx).
- 후속 조치 실기 확인: 설정 읽기 awk `HEND` 표시 4대 동작. xvm508 TC004/013/041 `key_missing_skipped:MAIN_STORAGE_TYPE` 후 통과. TC008 새 줄로 4대 통과. TC026/027 xvm508 제외·3대 통과. trx3208 TC004/013/041 `MAIN_STORAGE_TYPE 1->0` 적용·원복 3회 모두 정상(명령 깨짐 재발 없음, 재시도 경로는 이번에 안 탐).
- 종료 멈춤: 4대 모두 0회(xvm508 0/32, 13:09 에는 7/36). xvm508 TC011(SOFT_CYCLE)도 통과.
- crx3212 TC011 실패: killall 뒤 종료는 정상(16:50:03 `UNMOUNT(SD)`·`SHUTDOWN`). 재부팅 중 16:51:05(uptime 45s)에 로그가 끊기고 64초 뒤 16:52:09 `Loader Start`. 다음 부팅에 `(micom) SEND RESET`, `Err MICOM WATCHDOG`, `(LogWriter) WATCHDOG`. 부팅 중 멈춤 -> MICOM 워치독 리셋으로 보임(FW 결함 후보, 원인 미확인). 11/23~25 4대 9회 실행 중 `(LogWriter) WATCHDOG` 는 이 1건뿐.
  - TC 자체는 하네스 쪽 문제도 있음: `UNMOUNT` 는 실제로 찍혔는데 CHECK 가 못 봄. 부팅이 2번 이어져 자극 구간 버퍼가 잘린 것으로 추정(미확인).
- 표시 문제: trx3208 setting 이벤트에 값이 안 바뀐 키도 `DUAL_RECORD_TYPE 1->1` 로 changed 에 들어감(동작 영향 없음).

## 2026-11-25 자극 구간 버퍼 잘림 수정 (crx3212 TC011 검사 누락 원인)

백업: `automation/backups/action_buf_20261125/dut.py`

- 원인 확인: `action_buf` 는 4000줄을 넘으면 앞 1000줄을 버림. 16:33 crx3212 TC011 의 SOFT_CYCLE 구간은 워치독 리셋으로 부팅이 한 번 더 끼어 5223줄(186초) -> 앞 2000줄이 버려졌고 `UNMOUNT(SD)` 는 471번째 줄이라 같이 잘림. CHECK 는 버퍼에서 못 찾고 새 줄만 210초 기다리다 실패.
- 정상 사이클도 TC별 자극 구간이 중앙 3000~3200줄, 최대 3800줄이라 상한에 바짝 붙어 있었음.
- 수정: 상한을 상수로 빼고 `ACTION_BUF_MAX = 24000`, `ACTION_BUF_DROP = 4000` (dut.py 2곳). 실기 미검증(동작 변화는 버리는 시점뿐).
- 남은 점: 이 수정 뒤에는 같은 상황에서 TC011 이 통과함. 워치독 리셋 자체를 잡는 검사는 없음(`(LogWriter) WATCHDOG` / `MICOM WATCHDOG` 금지 문구 추가는 사용자 결정 대기).

## 2026-11-25 워치독 리셋 감시 추가 (사용자 승인)

백업: 시트 `spec_v2.xlsx.bak_20261125_watchdog`. `report.py` 는 따로 백업 안 함(함수 1개와 요약 줄 추가뿐, 기존 줄 변경 없음).

- TC224 에 ABSENT 15번째 `(LogWriter) WATCHDOG` 추가(STEP 17). TC224 자기 차례의 재부팅 구간만 봄.
- `report.py`: summary.txt 끝에 "워치독 리셋 N회" 와 건별 "시각 TC" 를 항상 찍음. 실행 폴더의 uart*.log 전체에서 `(LogWriter) WATCHDOG` 를 세고, 이벤트의 tc_start~tc_done 구간으로 TC 를 찾음. TC 판정에는 영향 없음.
- 검증: 16:33 실행 폴더 사본으로 요약 재생성 -> crx3212 "워치독 리셋 1회 / 16:52:57 TC011", xvm508 0회. 실기 실행은 미검증.

## 2026-11-25 crx3212 워치독 리셋 원인 확인 + Jira 초안 (미등록)

- 16:51 워치독 리셋의 원인은 부팅 중 Kernel panic. 순서: xHCI 호스트(`2f0580000.u3hst`) `HC died` -> RTL8723DU USB 분리 -> `ble` 프로세스가 hci0 여는 중 `rtk_btusb` `send_hci_cmd` -> `usb_submit_urb` 에서 Oops -> `Kernel panic - not syncing: Fatal exception` -> `Reboot failed -- System halted` -> 약 52초 뒤 MICOM 워치독 리셋.
- 빈도(연속 로그 11/13~25): `HC died` 는 crx 7/915부팅, vmc 26/910, trx 13/939, xvm 0/295. 대부분 부팅 35~46초대. rtk_btusb 패닉까지 간 건 이번 1건.
- 초안·디버그 발췌: `\\fs2\TEAM_ds1\FW팀\박상진\에이징랙\CRX3212_1.3.0.RC10_부팅중_KernelPanic_rtk_btusb_20261125_*` (Jira초안.md / 디버그.txt / 원문구간.log). Jira 등록은 안 함.
- 관련: CRX3212-521(RC7 완료, panic 뒤 꼬리 메시지 동일·호출 경로 미기재), CRX3212-523(bsd SEGV, 다른 원인).

## 2026-11-25 전원 자극을 전부 ACC_CYCLE 로 통일 (사용자 결정)

백업: `spec_v2.xlsx.bak_20261125_acc_only`

- `SPEC` 의 SOFT_CYCLE(killall -TERM dvr_app) 8개 TC(TC003/004/011/013/014/015/019/123)와 `BACKLOG` TC020 의 자극을 ACC_CYCLE 로 변경. CHECK·TIMEOUT 은 그대로. 이제 SPEC 자극은 ACC_CYCLE 45개뿐.
- 근거 확인: 16:33 실행의 ACC OFF 사이클(4대 134회)에서 이 TC 들이 보는 줄(SHUTDOWN, UNMOUNT, RECORD OFF/ON, close record file, ACC ON)이 대부분 출력됨. 원문 로그 기준으로 사이클당 0~4회 빠진 줄이 있음(커널 메시지 끼어듦으로 잘린 것인지 미확인) -> 다음 실행에서 간헐 실패가 생기는지 볼 것.
- 달라지는 점: xvm508 종료 멈춤이 나면 이 TC 들은 본 검사(SHUTDOWN/UNMOUNT/RECORD OFF)에서 실패함. "앱만 죽었을 때 스스로 재부팅하는 경로"를 보는 TC 는 없어짐. `soft_cycle()` 코드는 남겨둠.
- `HC died` 는 종료 방식과 무관: 11/13~25 부팅 중 `HC died` 39건 중 38건이 ACC OFF 뒤 부팅(crx 5/830, vmc 21/840, trx 12/844), killall 뒤는 1건(crx 1/49).

## 2026-11-25 야간 반복 실행 준비 (사용자 요청: 스크립트만)

- `run_until.ps1` 추가: 마감 시각(기본 내일 08:00)까지 `python run_all.py --source daemon` 을 연달아 실행. 마감 뒤에는 새 실행을 안 걸고, `STOP_LOOP` 파일이 있으면 현재 실행 뒤 멈춤, 5분 안에 끝난 실행이 3번 연속이면 멈춤. 기록은 `automation/loop_logs/loop_<시작시각>.log`. 문법 검사만 했고 실행은 사용자가 함.
- 11/26 08:05 에 야간 실행 결과 합산 분석 예약(Claude 세션 안에서만 유효).

## 2026-11-26 야간 반복 실행 합산 (11/25 18:49 ~ 11/26 07:40, 8회 완료)

`run_until.ps1`로 8회 완료, 9회차는 07:40 시작(분석 제외). 로그 파일만 읽음, spec/코드 변경 없음.

- 합계: TC 1,320건 중 통과 1,277 / 실패 3 / 건너뜀 40(TC030 32, trx TC225 8). ACC 사이클 1,304회, 종료 멈춤 0회(xvm508 0/312), 워치독 리셋 0회.
- 실패 3건
  - vmc8pro TC004 (8회차 06:17): `(micom) System tu[   35.311754] rtk_btcoex: Close BTCOEX` / `rned on by ACC ON` 로 줄이 쪼개짐. 장비는 정상(RECORD ON(SD) 06:12:57). KmsgSplicer가 이 건을 왜 못 이었는지는 미확인.
  - trx3208 TC155 (3회차 23:09): 설정 쓰기 명령이 전송 중 깨짐(`awk: /mnt/user0/config/settingss_set.ini: No such file`), 재시도는 rc=3. 백업으로 원복됨, 이후 5회는 통과. 깨진 명령이 setting.ini를 비웠을 가능성 있음(미확인) - 쓰기 명령 구조 보강 필요.
  - trx3208 TC146 (7회차 05:42): 종료 중 `dteg_tp283x_power_off` 직후 `iaddr:0x44 write failed` 59줄. 같은 현상이 8회 동안 trx 9회, xvm508 9회, crx 1회, vmc 1회 있었는데 TC146은 1번만 잡음(ABSENT는 CHECK가 읽은 줄만 봄).
- 판정에 안 잡힌 이상
  - `Kernel panic - not syncing: Attempted to kill init!`: crx3212 1회(06:53:48, TC036), xvm508 1회(06:13:48, TC007). ACC OFF 종료에서 `reboot: Power down` / `Power off` 뒤 약 1초 후 패닉, 10초 뒤 자동 재부팅. 11/25의 rtk_btusb 패닉과 다른 건. TRX-88과 증상 같음.
  - trx3208 `SEGV: pid is 600 : name is dvr_app` 1회(02:14:28, TC041 종료 중).
  - `HC died`: vmc 3 / crx 4 / trx 5 / xvm 0 (부팅 1,382회 중 12회). rtk_btusb Oops 패닉 0회.
- `Reboot failed -- System halted`(crx 15, trx 61)는 SETTING 적용 재부팅(`reboot`)마다 나오고 3~5초 뒤 정상 부팅됨. 이상 아님.
- 실기 확인: ACC OFF로 바꾼 8개 TC 232건 중 실패 1건(위 TC004, 줄 쪼개짐). crx TC011 8/8 통과(버퍼 상한 24000). TC224 워치독 ABSENT는 워치독이 안 나와 검출 경로 미확인.

## 2026-11-26 종료 중 Kernel panic(kill init) Jira 초안

- TRX-88(Backlog, 담당자·댓글 없음, TRX 프로젝트 읽기전용)과 같은 현상으로 확인. QC 로그(27번 시료)도 `Power off` 약 1초 뒤 같은 panic.
- 연속 로그 11/13~11/26: crx3212 2/1,202(11/13 X617.1, 11/26 RC10), xvm508 1/521, vmc 0/937, trx 0/1,242.
- panic 시점 ACC는 OFF(하네스는 Power down 확인 8초 뒤 ACC ON). 재부팅이 panic 타이머 때문인지 ACC ON 때문인지는 구분 못 함.
- 초안·발췌 저장(미등록): `\\fs2\TEAM_ds1\FW팀\박상진\에이징랙\CRX3212_XVM508_종료중_KernelPanic_kill_init_20261126_*`, 원문구간 2개.

## 2026-11-26 설정 쓰기 명령 보강 (사용자 승인)

배경: 11/25 23:09 trx3208 TC155 에서 쓰기 명령이 UART 전송 중 깨졌고 재시도는 rc=3. 한 줄 명령(`awk ... > tmp && cat tmp > setting.ini`)이라 중간이 빠지면 설정 파일을 비울 수 있는 구조였음.

- `harness/dut.py` (백업 `automation/backups/setting_write_20261126/dut.py`)
  - `_AWK_SET` 은 임시 파일(`/tmp/harness_set.ini`)만 만든다. 설정 파일로 가는 리다이렉트 제거.
  - `_setting_set` 3단계: 임시 파일 생성 -> 임시 파일을 다시 읽어 줄 수(원본과 같음)·키 값 검증 -> `cp tmp setting.ini && sync`. 어느 단계든 실패하면 처음부터 1회 재시도(rc=3 포함). 끝나면 임시 파일 삭제.
  - `_setting_read(sec, key, path)` 추가(값 목록, 줄 수). `_setting_get` 은 이를 호출.
  - `restore_settings` 원복도 `cat bak > path` 대신 `cp bak path`, md5 불일치면 1회 재시도.
- 키 하나당 셸 명령이 1개에서 5개로 늘어남(2~3초 추가 예상).
- 검증: 가짜 셸 시험 11가지 통과(생성 깨짐, 빈 임시 파일, 줄 빠짐, rc=3, cp 실패, 2회 연속 실패 시 원본 보존, 원복 cp 실패). py_compile 통과. 실기 미검증 - 다음 실행에서 SETTING TC(TC004/013/041/089/155) 적용·원복 확인할 것.

## 2026-11-26 summary.txt 에 종료 중 i2c 0x44 쓰기 실패 집계 추가 (사용자 승인)

배경: TC146(TRX-89 회귀)은 자기 ACC 사이클 1회만 본다. 야간 8회 동안 0x44 실패는 trx 9회, xvm508 9회, crx 1회, vmc 1회였는데 TC146 사이클에 걸린 건 1회뿐.

- `harness/report.py` (백업 `automation/backups/summary_0x44_20261126/report.py`)
  - `_mark_hits(run_dir, events, mark, merge_s)` 로 일반화(워치독 집계도 이걸 씀). 붙어 나온 줄은 10초 안이면 한 건. 자정 넘긴 TC 구간도 맞게 찾음.
  - summary.txt 끝에 "종료 중 i2c 0x44 쓰기 실패 N회 / ACC 사이클 M회" + 건별 "HH:MM:SS TCxxx". 판정에는 영향 없음.
- TC146 과 spec 은 그대로.
- 검증: 야간 8회 로그 재생 결과 vmc 1 / crx 1 / trx 9 / xvm 9 로 직접 센 값과 일치. 실행 폴더 사본으로 write_summary 통과.

## 2026-11-26 i2c 집계에 0x45 추가, Jira 초안 (사용자 승인)

- TRX-89(0x44, 완료)는 "TRX-87에서 같이 수정"으로 닫혔으나 MR !91/!102 는 dvr_app 종료 순서 수정뿐(i2c 무관). 수정 버전에서 QC가 0x45로 다시 올린 게 TRX-122(Backlog).
- `harness/report.py`: summary.txt 줄을 "종료 중 i2c 쓰기 실패 0x44 N회, 0x45 M회 / ACC 사이클 K회"로 변경, 건별 줄에 주소 표시. TC146 판정은 0x44 그대로.
- 연속 로그 11/13~26 (종료 횟수 / 0x44 / 0x45): trx RC10 656/16/10, xvm 2e8a59 403/11/5, crx RC10 623/1/12, vmc RC10 395/3/10. 전부 종료 구간. 0x44는 chip 1(0x88 read), 0x45는 chip 0(0x8a read)과 함께 나옴.
- 초안 저장(미등록): `\\fs2\TEAM_ds1\FW팀\박상진\에이징랙\CRX3212_1.3.0.RC10_종료중_i2c_write_failed_20261126_Jira초안.md` + 원문구간 2개(TRX3208 0x44, 0x45).

## 2026-11-26 summary.txt 에 크래시 집계 추가 (사용자 승인)

배경: 회귀 TC(TC223 SEGV, TC224 Kernel panic)는 자기 ACC 사이클 1회만 봐서 야간 패닉 2건·SEGV 1건을 모두 놓침(다른 TC 도중 발생, 해당 TC는 통과).

- `harness/report.py`: `CRASH_MARKS`(Kernel panic / SEGV / HC died)를 실행 전체 uart 로그에서 세서 summary.txt에 "이름 N회" + 건별 "HH:MM:SS TCxxx 내용"(패닉 사유, SEGV 프로세스 이름). 판정 영향 없음. `_mark_hits`에 `detail` 인자 추가.
- 검증: 야간 8회 재생값이 직접 센 값과 일치(패닉 crx 1·xvm 1, SEGV trx 1, HC died vmc 3·crx 4·trx 5). 실행 폴더 사본 2개로 write_summary 통과.
- 새 TC 추가 없음. 미처리: NOT_AUTOMATABLE TC070/TC145(TRX-87 SEGV) 사유가 "로그 검증 불가"로 돼 있으나 실제로는 TC223과 중복 - spec 수정은 사용자 결정 대기.

## 2026-11-26 NOT_AUTOMATABLE TC070/TC145 사유 정정 (사용자 승인)

- `spec_v2.xlsx` (백업 `spec_v2.xlsx.bak_20261126_dup`): TC070(CRX3212-151), TC145(TRX-87)의 BLOCKED_BY 를 "로그 검증 불가 (UI·설정툴 항목)" 에서 "중복: TC223 이 같은 문구(SEGV: pid is)를 ABSENT 로 감시" 로 수정. 둘 다 종료 중 dvr_app SEGV 로, 로그로 잡히는 증상.
- SPEC 시트는 그대로(47 TC, 막힘 0). 실행 결과 영향 없음.

## 2026-11-26 반복 실행 재시작(09:19:58, 마감 11/27 08:00) 1회차 중간 확인 (10:15)

- 설정 쓰기 3단계 실기 동작 확인: trx3208 TC004·TC013 에서 `MAIN_STORAGE_TYPE 1->0` 적용·원복 정상(`cp /tmp/harness_set.ini` 4회, 오류 0). vmc/crx 는 같은 값이라 건너뜀, xvm508 은 키 없음 건너뜀. TC089(crx)·TC155(trx)는 아직 차례 전.
- xvm508 종료 멈춤 재발: 16사이클 중 13회, 이 때문에 TC003·TC011 실패. 직전 9회차(07:40)는 0/39.
- 단서: 멈춤은 웹소켓을 쓴 부팅에서만 나옴. 11/24~11/26 xvm508 14개 실행 기준, 웹소켓 사용 부팅(`(dms4:WS) websocket thread create` / `websocket to wss://gwa.vehiclets.com/dms7ws is connected`)은 멈춤 46·정상 22, 미사용 부팅은 멈춤 0·정상 400여 회. 11/25 16:33 ~ 11/26 08:47 은 전부 웹소켓 미사용이라 0회였고, 09:20 부터 다시 웹소켓 사용. FW 는 같음(2e8a59_261120), RC2.A6 에서도 같은 양상. 웹소켓 사용 여부가 무엇으로 바뀌는지(서버 설정 추정)는 미확인.
- 멈춘 부팅은 `(dms4:WS) cancel net stop` → `websocket thread exit` 뒤 `upload exit done`·`NET process Die` 없이 `wait network (N sec)` 53회 반복 후 강제 차단(ACC OFF 후 162초).

## 2026-11-26 xvm508 종료 멈춤 원인 조건 확인, Jira 초안 (사용자 승인)

- 조건: 웹소켓(DMS7) 접속 상태에서 `Websocket API Request : UploadEvent(n)` 요청 뒤 전송 시작(`CWebSocket send seq(n) ... +`) 전에 ACC OFF. 연속 로그 11/13~26: 웹소켓 부팅 132회 중 멈춤 95, 그중 93건이 이 상태. 이 상태에서 정상 종료 0건. HTTP 부팅 488회는 멈춤 0.
- 멈추면 `websocket thread exit` 뒤 `upload exit done`·`NET process Die` 없이 `wait network` 53회, POWER OFF SYNC 60초에서 로그 끊김. 다음 부팅에서 `AVFILE3: recovering journal` 30/30(정상 종료 뒤 0/43).
- trx/crx/vmc 는 웹소켓 접속 로그 자체가 없음. 랙 ACC OFF 가 부팅 후 약 50초라 이벤트 업로드 준비 구간에 걸림.
- 관련: CRX3212-270(DMS5/7 접속 중 설정 업로드 시 59초 대기 후 재부팅, Backlog) - 끝 증상 같음, 동일 원인 여부 미확인.
- 초안 저장(미등록): `\\fs2\TEAM_ds1\FW팀\박상진\에이징랙\XVM508_2e8a59_261120_웹소켓_종료멈춤_20261126_Jira초안.md` + 멈춤/정상 원문구간 2개.

## 2026-11-27 반복 실행이 3회차 뒤 멈춘 원인과 수정 (run_until.ps1)

- 증상: 11/26 09:19 시작한 반복 실행이 3회차(16:27~18:02) 측정을 끝낸 뒤 `[3] 실행 끝` 을 못 찍고 14시간 멈춤. 4회차 이후 없음.
- 원인: 루프를 띄운 PowerShell 창이 선택 모드에 걸림 (창 제목 "선택 관리자: Windows PowerShell", HKCU\Console QuickEdit=1).
  창 안을 마우스로 클릭하면 화면 출력이 막히고, run_all.py 가 끝에서 결과를 print 하다가 멈춘다.
  4대 run.out 이동·summary 재생성은 모두 끝난 상태였다 (남은 코드는 print 뿐).
- 수정: run_until.ps1 이 시작할 때 그 창의 빠른 편집 모드를 끄고(SetConsoleMode, 0x40 제거), 끝나면 되돌린다. 못 끄면 경고를 찍는다.
- 검증: 문법 검사 통과. 새 콘솔 창에서 before 0x1F7(켜짐) -> 0x1B7(꺼짐) -> 되돌림 0x1F7 확인. 실제 루프에서는 아직 안 돌려봄.
- 백업: automation/backups/quickedit_20261127/run_until.ps1

## 2026-11-27 설정값 읽기 오판 수정 + summary 에 "TC 끝난 뒤 오류" 표시

- 11/26 반복 실행 3회 결과: 1회차 trx TC155 실패(가짜), xvm TC003/TC011 실패(웹소켓 종료 멈춤). 2·3회차 TC 실패 0, 종료 멈춤 0.
- trx3208 TC155 (11/26 10:34) 원인: 명령 에코 중간에 dvr 로그가 끼어 `echo` 글자가 깨짐 -> shell() 이 에코 줄을 출력 시작으로 봄 -> 에코 안의 `print "HVAL[" x "]"` 에서 `" x "` 를 값으로 읽음. 장비 값은 정상(HVAL[0]).
- 수정 (harness/dut.py)
  - shell(): 시작 마커 뒤에 `;` 가 붙은 줄은 에코로 본다.
  - _AWK_GET: `"HVAL" "[" x "]"`, `"HEND" "[" NR "]"` 로 떼어 써서 에코에 `HVAL[` / `HEND[` 가 안 나오게 함. 장비 출력은 그대로 HVAL[값].
- `Reboot failed -- System halted`: SETTING TC 의 `reboot` 마다 금지 패턴에 걸려 teardown error (crx TC089, trx TC004/013/041/155). 11/25 밤부터 매 회차 rc=1 의 원인인데 summary 에는 "실패 없음" 으로만 나왔음.
  - 수정 (conftest.py, harness/report.py): teardown 실패를 `teardown_error` 이벤트로 남기고 summary 에 "TC 끝난 뒤 오류 N건" 과 걸린 줄을 찍는다. 판정은 안 바꿈.
  - 금지 패턴에서 뺄지는 보류. 정상 동작인지 개발자 확인 필요.
- 검증: 10:34 실제 로그 재생 -> ['0'] 1255 로 읽힘. 정상/프롬프트 붙은 에코/키 없음 경우 통과. 3회차 crx 폴더 사본으로 summary 출력 확인. 이벤트 없는 옛 실행은 출력 그대로.
  - 미검증: 바뀐 awk 문구의 실기 실행(PC 에 awk 없음), conftest 훅(pytest 를 돌리지 않음). 다음 실행의 첫 SETTING TC 에서 확인됨.
- 백업: automation/backups/echo_teardown_20261127/

## 2026-11-30 주말 반복 실행(11/27 16:43 ~ 11/30, 40회) 원인 확인 - crx3212/trx3208/vmc8pro

- 루프 39회 완료 + 40회차 진행 중 확인. 회차 평균 96.5분, 멈춤 없음. 빠른 편집 끄기 동작.
- xvm508 은 11/27 15:57 에 콘솔에서 XVM508_1.0.1.img 로 바뀐 상태(직전 1.1.0.RC2)라 이번 분석에서 제외.
- 장비 쪽 (FW 결함 후보)
  - crx3212 종료 중 `Kernel panic - not syncing: Attempted to kill init` 7회 / ACC 1,566회 (11/27 19:08, 11/28 11:38, 11/29 02:52·08:18·14:34·22:19, 11/30 07:56). 전부 `reboot: Power down` 직후.
  - dvr_app 종료 중 비정상 종료 3회: trx 11/27 22:14:08 return code(134), 직전 `corrupted size vs. prev_size in fastbins` / `Aborted`. trx 11/28 14:01:03 return code(141), RECORD OFF 전에 종료. crx 11/29 12:23:19 return code(255). 셋 다 SHUTDOWN/UNMOUNT 로그 없음, trx 2건은 다음 부팅에 `(LogWriter) POWER LOSS`. 하네스는 "종료 멈춤" 으로 셈.
  - crx 11/29 16:31:59 `SEGV: pid is 593 : name is dvr_app` 1회.
  - vmc8pro 11/30 02:43 종료 멈춤 1회: NET process Die 뒤 `(dvr_app) 2: metadata, alive` 반복, POWER OFF SYNC 59초까지 감, SHUTDOWN 없음.
  - trx 커널 WARNING: 8723du `rtw_join_done_chk_ch` / `rtw_sta_mstatus_disc_rpt`(11/27 23:09), workqueue.c:857/892/1679 (Power down 직후 2회, 11/30 03:46 동작 중 1회).
  - i2c 0x44 TC146 실패 crx 1, trx 1 (기존 건).
- 하네스 쪽
  - "명령 응답 없음" 11건(trx 8, vmc 2, crx 1): 장비로 보내는 명령 글자가 빠짐 (`ec __E_..`, `echo _E_..`, awk 중간 유실). 전부 SETTING TC. 한 번 나면 백업이 남아 같은 회차의 뒤 SETTING TC 가 "원복 안 된 백업" 으로 연달아 막힘(trx 5건). 다음 회차 시작 때 복구됨.
  - LogWriter 줄이 커널 메시지에 잘려 TC 실패 2건: vmc TC028(SYSTEM_DRID 줄 유실), trx TC015(`RECORD OFF(HD` 에서 끊김).
  - crx TC013 1건: 그 부팅에서 MOUNT(SD) 가 ACC OFF 뒤(51.5초)에 나와 SD/HDD 녹화가 시작 전이었음. RECORD OFF(SD) 가 나올 수 없는 사이클.
- 미확인: crx 다음 부팅 POWER LOSS 45회의 내역, HC died(vmc 31/crx 18/trx 37) 추이.

## 2026-11-30 설정 명령 재전송 + 남은 백업 자동 원복 + 앱 종료 코드 집계 + Jira 초안

- harness/dut.py
  - shell(retry=True): 끝 표시가 안 오면 Ctrl-C 를 보내고 한 번 다시 보낸다. 설정 관련 명령 11곳(읽기 awk, 임시 파일 생성, cp, rm, md5sum, ls, 백업 cp)에만 적용. 다른 명령은 예전 그대로.
  - apply_settings: 남은 백업이 있으면 InfraError 로 끝내지 않고 그 자리에서 원복(재부팅 포함)한 뒤 진행.
  - restore_settings: 백업 md5 를 모를 때(앞 TC 가 끊김, 지난 실행) 백업과 설정 파일의 줄 수가 다르면 덮지 않고 InfraError (백업 보존). _line_count() 추가.
- harness/report.py: summary 에 "앱 비정상 종료(종료 코드 0 아님) N회 / 앱 종료 M회" 추가. 판정 영향 없음.
- 검증(가짜 셸/실제 로그): 끝 표시 깨진 응답 -> 재전송으로 성공, retry 없는 호출은 예전처럼 InfraError. 남은 백업 3경우(같은 줄 수 -> 원복 후 적용, 줄 수 다름 -> 멈춤·백업 보존, 백업 없음 -> 예전 흐름). 주말 실행 3개로 return code 134/141/255 가 summary 에 찍힘. 실기에서는 아직 안 돌림.
- 줄 잘림(TC028, TC015)은 스플라이서 문제가 아니라 수신 바이트 자체가 없는 것으로 확인 (uart.log 원문에 뒷부분 없음). PC 수신 버퍼는 이미 128KB. 수정 없음.
- Jira 초안 (미등록, \\fs2\TEAM_ds1\FW팀\박상진\에이징랙)
  - CRX3212_XVM508_종료중_KernelPanic_kill_init_20261126_Jira초안.md: 주말 빈도(crx 7/1,574) 표 추가
  - CRX3212_TRX3208_1.3.0.RC10_종료중_dvr_app_비정상종료_20261130_Jira초안.md + 원문구간 3개
  - VMC8PRO_1.3.0.RC10_종료멈춤_metadata_alive_20261130_Jira초안.md + 원문구간 1개
- 백업: automation/backups/retry_exitcode_20261130/

## 2026-11-30 모니터(8777) 화면이 안 뜨던 원인과 수정 (monitor.py)

- 증상: http://127.0.0.1:8777/ 가 안 뜸. 첫 페이지는 1초, /api/events 는 20초 걸림. PC CPU 100% (4코어), monitor.py 2개(8777 crx, 8780 xvd302)가 각각 코어 1.7~1.9개 사용.
- 원인: 화면이 0.5초마다 장비 4대 이벤트, 0.4초마다 로그를 묻는데, 물을 때마다 duts.yaml 을 다시 읽고 실행 폴더 전체(장비당 215개)를 훑음. 폴더가 쌓일수록 느려짐.
- 수정: _base_dir 30초, _run_dir 3초 동안 결과를 기억. 화면 1개의 20초치 폴링 CPU 15.9초 -> 0.39초.
- 8777 모니터만 재시작(PID 7624 -> 새 프로세스). 재시작 후 응답 10~80ms, 모니터 CPU 13%, PC 전체 15%.
- xvd302 모니터(8780)는 손대지 않음.
- 백업: automation/backups/monitor_cache_20261130/monitor.py

## 2026-11-30 로그 뷰어(8778) 무응답 원인과 수정 (crx-continuous/web_view.py)

- 증상: http://127.0.0.1:8778/ 가 15초 넘게 응답 없음. 프로세스 메모리 1.1GB, 누적 CPU 235,000초.
- 원인: _tail_lines() 가 마지막 300줄을 보여주려고 로그 파일 전체를 읽음. 연속 로그는 200MB 에서 회전하는데 화면이 0.4초마다 물음.
- 수정: 파일 끝 256KB 만 읽음(줄이 모자라면 최대 8MB 까지 넓힘). 202MB 파일에서 1.67초 -> 0.033초, 결과는 예전과 동일(빈 파일·끝 줄바꿈 없음·CR·긴 줄·한글 비교).
- web_view 만 재시작. 로거 4개(17005~17008)는 별도 프로세스라 영향 없음. 진행 중인 캡처 없었음(마지막 10/13).
- 백업: crx-continuous/backups/web_view_tail_20261130/web_view.py

## 2026-12-03 1.3.0.RC11 대응 TC 추가 (spec_v2.xlsx)

- 배경: crx3212/vmc8pro/trx3208 이 FOTA 로 1.3.0.RC11 로 올라감. RC10 대비 BSD LIB 가 CHI_DB_DJ0_1.2.0 -> CHI_DB_DT0_2.0.0 (CRX3212-674), ADAS 는 CHI_DA_DT0_1.1.0 그대로.
  GitLab 에 1.3.0.RC10 / RC11 태그가 없어 RC11 포함 커밋은 확정 못 함 (crx_1.3.x 최신 00936f06 기준으로 추정: 674, 672, 688, 655, 687).
- SPEC 추가 (PRODUCT CRX,TRX,VMC)
  - TC228 AI 라이브러리 버전 확인: adas-lib 1.1.0, bsd-lib 2.0.0, BSD 배포일 2026-11-27 09:30. 순서 무관.
  - TC229 BSD LIB 2.0.0 초기화·기본 zone·프레임 처리: `UpdateConfig i:3 zone_usage:4,4,0 safety_osd:1`, `BSD statistics.. ch3 total N`, 금지 3개(DtegAIBSD2Configure failed / DtegAIBSDProcess failed / UpdateBsd checkValidBsdZone ch:3).
  - TC230 BSD zone 좌표가 일직선이면 기본 zone 복구: SETTING BSD_CAM3_PT0_Y0=0.555, Y3=0.555 -> actual_setting.ini 의 Y0/Y3 가 0.696, PT0_NUM 이 4 인지 SHELL_CHECK. 알림음 키는 안 건드림.
  - TC224 step18 추가: `failed Write (mdx batch` 금지 (CRX3212-655).
- BACKLOG 추가: TC231(꼭지점 수 3/12), TC232(Safety zone PT2). 장비 setting.ini 에 PT#_NUM / PT2 / EVENT2_OSD 키가 없어서(3대 읽기 전용 grep 으로 확인, 실행 중 값은 actual_setting.ini 에 4/4/0) 하네스 SETTING 으로 못 바꿈. "없는 키 추가" 기능이 먼저 필요.
- 자동화 못 넣은 것: 672(프레임 시각, 영상 분석 필요), 688(LTE MTU, 랙에 모뎀 안 잡힘), 687(HWV-2403 타코 보드 없음), 655 정상 동작(로그 없음).
- 검증: spec.load 직접 호출(전체 50 TC, CRX 44 / TRX 48 / VMC 43 / XVM 39 실행 대상, XVM 에는 228~230 미적용). 12/3 10:21 RC11 부팅 로그 3대에서 TC228·TC229 CHECK 전부 검출·ABSENT 0건, 10:15~10:17 RC10 부팅에서는 TC228 step2·3, TC229 step2 미검출(의도대로). TC230 정규식은 샘플 출력으로만 확인.
- 실기 미확인: TC230. 앱이 부팅 때 setting.ini 를 다시 쓰면 하네스의 "재부팅 후 값 확인"에서 설정 적용 실패로 끝날 수 있음 -> 첫 실행 결과 확인 필요.
- 백업: spec_v2.xlsx.bak_20261203_rc11

## 2026-12-03 SETTING 에 "없는 키 추가"(+) 기능 + TC231~233

- 배경: RC11 BSD 꼭지점 수(PT#_NUM)·Safety zone(PT2) 키가 장비 setting.ini 에 없어, 값만 바꾸는 기존 SETTING 으로는 TC 를 못 돌림.
- harness/spec.py: SETTING 값 앞 "+" = 키가 없으면 추가 (`+BSD_CAM3_PT0_NUM=3`). setting_is_addable(), TestCase.addable_settings. "?"(없으면 건너뜀)는 그대로. 소리 키 0 만 허용 규칙도 그대로 적용됨.
- harness/verdict.py: apply_settings 에 addable 전달.
- harness/dut.py
  - _AWK_CNT / _AWK_ADD, _add_anchor(), _setting_add(): 같은 계열 키(이름을 뒤에서 '_' 단위로 줄여 찾음)의 마지막 줄 뒤에 한 줄 넣음. 없으면 [SECTION] 머리줄 뒤. 임시 파일에서 "줄 수 +1, 값 일치" 확인 뒤에만 cp. 줄 끝 CR 은 앞 줄을 따름.
  - apply_settings(addable=): "+" 키는 0개여도 통과시키고 추가. changed 에 before="(키 없음)", added=True.
  - 백업 직후 `md5sum bak > bak.md5` 를 장비에 남김. restore_settings 가 md5 를 모를 때(앞 TC 끊김·지난 실행) 이 기록과 대조. 기록이 없으면 예전처럼 줄 수 비교. (키를 추가하면 줄 수가 달라져 예전 검사만으로는 정상 백업도 막힘)
  - _remove_bak: bak.md5 도 같이 지움.
- 실기 검증(crx3212, /tmp 사본을 설정 파일로 두고 재부팅 없이. 실제 setting.ini 는 읽기만, 끝난 뒤 md5 동일 확인): 키 3개 추가+값 1개 변경 -> 줄 수 +3·값·위치·CR 유지 OK / "+" 없는 없는 키는 예전처럼 SettingError / 남은 백업 자동 원복(줄 수 달라도 md5 기록으로 통과) / 넣을 자리 없는 키 SettingError·백업 안 남음 / 섹션 머리줄 뒤 삽입 / 잘린 백업은 InfraError 로 덮지 않음. 전부 OK.
- 로컬 PC 에는 awk 가 없어 awk 문은 장비 busybox 로만 확인함. vmc8pro·trx3208 에서는 안 돌려봄(같은 FW 계열).
- spec_v2.xlsx: BACKLOG 의 TC231/232 를 SPEC 으로 옮기고 TC233 추가. LEGEND 에 "+" 설명 추가.
  - TC231 꼭지점 수 3: +BSD_CAM3_PT0_NUM=3 -> HARD_REBOOT -> `UpdateConfig i:3 zone_usage:3,4,0`, ch3 통계, 금지 2개.
  - TC232 Safety zone 사용: +BSD_CAM4_PT2_NUM=3, +PT2_X1=1, +PT2_Y2=1 -> `UpdateConfig i:4 zone_usage:4,4,3 safety_osd:1`, ch4 통계, 금지 2개.
  - TC233 Safety 좌표 일직선 -> 미사용: +BSD_CAM4_PT2_NUM=3 만 -> `UpdateBsd checkValidBsdZone ch:4 i:2 num:3` 후 `zone_usage:4,4,0`.
  - 꼭지점 수 12 는 안 넣음 (좌표 키 16개를 더 추가해야 해서 UART 명령이 너무 많음).
- 전체 53 TC (CRX 47 / TRX 51 / VMC 46 / XVM 39 실행 대상).
- 실기 미확인: TC230~233 은 TC 로는 아직 한 번도 안 돌림. 기대 로그는 FW 소스(00936f06) 기준.
- 백업: automation/backups/add_key_20261203/ (dut.py, spec.py, verdict.py), spec_v2.xlsx.bak_20261203_addkey

## 2026-12-03 TC228 step3 기대 문자열 축소
- 11:11 실행 결과: TC229~233 은 vmc8pro/crx3212/trx3208 모두 통과. "+" 키 추가·원복도 3대에서 정상.
- crx3212 TC228 step3 만 실패. UART 로그에서 `(bsd) BSD Init Version:CHI_DB_DT0_2.0.0 ` 뒤에서 줄이 끊겨 `ReleaseDate:2026-11-27 09:30` 이 다음 줄로 저장됨(12:40:03). FW 문제 아님.
- spec_v2.xlsx TC228 step3 VALUE: `(bsd) BSD Init Version:CHI_DB_DT0_2.0.0 ReleaseDate:2026-11-27 09:30` -> `ReleaseDate:2026-11-27 09:30`. 버전은 step2 가 봄.
- 같은 실행 로그 3대분으로 확인: 새 문자열은 BSD Init 줄(167회)과 끊긴 줄(1회)에만 걸림.
- 한계: 새 문자열 안에서 줄이 끊기면 여전히 실패함.
- 백업: spec_v2.xlsx.bak_20261203_tc228

## 2026-12-07 TAG fresh_boot 추가 (TC228/TC229 직전 부팅 줄 오매칭)
- 12/6 23:03, 12/7 08:09 실행에서 TC229 가 6건 중 4건 실패(vmc8pro 2, crx3212 1, trx3208 1). FW 문제 아님. 실패한 부팅에서도 BSD Init / UpdateConfig i:3 zone_usage:4,4,0 은 정상 출력, 통계도 로그가 남은 2건은 정상(vmc 8.5fps, crx 12.7fps).
- 원인: 앞 TC(TC228)가 `(bsd-lib) library version` 까지만 보고 끝나면 앱이 아직 올라오는 중. TC229 가 ACC 를 꺼도 장비는 10초 넘게 더 돌아서, 직전 부팅의 `BSD Init Version` / `UpdateConfig i:3` 줄이 TC229 의 action_buf 에 들어감. _await_one 은 action_buf 를 시각 구분 없이 훑으므로 step1·2 가 그 줄로 통과. step3 의 180초(PREV_STEP)는 그 줄 시각부터 세어져 새 부팅의 첫 통계(부팅 후 약 115초)보다 먼저 끝남.
  - trx3208 은 `BSD Init Version` 줄이 부팅마다 두 번(배포일 있는 줄, 0.2초 뒤 없는 줄) 찍혀서 두 번째 줄만 걸렸고, step2 가 30초 기준을 넘긴 채 바로 실패.
  - 12/3 vmc8pro 11:11 통과도 같은 오매칭이었고 180초 중 179.8초에 걸려 통과한 것. TC228 step3(배포일)도 3건이 직전 부팅 줄로 통과했었음.
- harness/verdict.py: FRESH_BOOT_TAG, _drop_before_last_boot() 추가. TAG 에 fresh_boot 가 있으면 자극이 끝난 뒤 action_buf 에서 마지막 `Loader Start` 앞 줄을 버림. 버퍼에 Loader Start 가 없으면 그대로 둠. 버렸으면 events.jsonl 에 kind=buf_trim (dropped, kept) 를 남김. 태그 없는 TC 는 동작 변화 없음.
- spec_v2.xlsx: TC228, TC229 의 TAG 에 fresh_boot 추가, STEP 0 비고에 사유 기록. 다른 TC 는 안 건드림.
- 주의: 종료 로그(ACC Remove, SHUTDOWN, POWER OFF duration 등)를 보는 TC 에는 붙이면 안 됨. 그 줄이 같이 버려짐.
- 검증(장비에 보낸 것 없음): 12/3~12/7 실행 8개 x 3대의 uart.log + events.jsonl 을 실제 _run_tc_body 에 다시 태움(scratchpad replay_fresh.py). 태그 없이 돌리면 실제 실패 중 3건이 같은 줄·같은 사유로 재현, 태그를 달면 TC228/TC229 모든 스텝이 새 부팅 줄에 걸림. vmc8pro 12/7, crx3212 12/7 은 PASS 로 바뀜. vmc8pro 12/6, trx3208 12/7 은 step1·2 는 새 부팅 줄로 통과하지만 당시 다음 TC 가 통계 전에 전원을 꺼서 step3 은 로그로 판정 불가.
- 한계: 실기에서 수정본으로는 아직 안 돌림. 재판정은 uart.log 시각으로 버퍼를 다시 만든 것이라 실제와 0.2~0.5초 어긋날 수 있음(trx3208 12/7 은 시작을 0.5초 당겨야 예전 오매칭이 재현됨). 같은 구조(부팅 완료 뒤 늦게 나오는 줄을 보는 재부팅 TC)의 다른 TC 는 점검 안 함.
- 백업: automation/backups/fresh_boot_20261207/verdict.py, spec_v2.xlsx.bak_20261207_freshboot

## 2026-12-07 fresh_boot 를 TC016/TC040/TC226 에 추가 (전수 점검 1차)
- 전수 점검(11/29 이후 실행, 재부팅 TC 44개의 통과 CHECK 스텝 77개): 직전 부팅 줄에 걸린 횟수가 TC016 68/97, TC226 step2 62/93, TC040 step1·2 약 18/97. 드물게(1~5/97) 걸린 TC 와 종료 로그를 보는 TC(TC003, TC007 s2, TC011, TC013~015 s2, TC019)는 이번에 안 건드림.
- spec_v2.xlsx: TC016, TC040, TC226 의 TAG 에 fresh_boot 추가, STEP 0 비고에 사유 기록. 세 TC 모두 ABSENT 스텝 없음. 코드 변경 없음. 태그 말고 CHECK 값·제한시간이 그대로인지 수정 전후 로드 결과로 비교함(53개 TC).
- 달라지는 점:
  - TC040: 두 줄은 부팅 초기화 때(BOOT 전)와 BOOT 뒤 약 25~40초의 주기 정리 때 두 번 나옴. 초기화 쪽 줄은 커널 메시지와 섞여 끊기거나 `found disk_type(2) rtx count 0` 이 빠지는 부팅이 있어, 그럴 때는 주기 정리 줄을 기다림. TC 가 최대 40초쯤 길어질 수 있음(제한 60초).
  - TC226: rec_i_first 가 항상 새 부팅의 첫 통계(BOOT 뒤 54~59초)에서 잡힘. 그전 값은 직전 부팅 값이 섞여 있어 추이를 볼 때 12/7 앞뒤를 구분할 것. TC 가 매번 약 1분 걸림.
- 검증(장비에 보낸 것 없음):
  - 재판정(scratchpad replay3.py, 실제 _run_tc_body): 태그를 달면 세 TC 모두 직전 부팅 줄 매칭 0건. TC016 은 97건 전부 통과.
  - 재판정으로는 TC040/TC226 의 뒤 스텝을 다 못 봄(당시 다음 TC 가 곧 전원을 꺼서 로그가 끊김). 그래서 부팅 단위로 따로 셈(boot_stat3.py): BOOT 뒤 제한시간 이상 켜져 있던 부팅에서 새 부팅 줄만으로 TC040 step1 298건·step2 342건, TC016 33건 모두 제한 안에 나옴. TC226 통계 줄은 vmc8pro/crx3212/trx3208 146건 모두 BOOT 뒤 60초 안.
  - xvm508 은 통계 줄이 없는 부팅이 45건 중 9건(TC011/030/124/166/223/224 구간, TC226 자신의 부팅은 아님). 원인은 안 봄.
- 한계: 실기에서는 아직 안 돌림.
- 백업: spec_v2.xlsx.bak_20261207_freshboot2

## 2026-12-07 fresh_boot 2차 확대 (12개 TC) + ABSENT 는 버린 줄도 보도록 수정
- spec_v2.xlsx: TC001, 002, 004, 006, 008, 009, 010, 012, 039, 041, 209, 224 의 TAG 에 fresh_boot 추가, ACTION 행 비고에 사유 기록. 전수 점검에서 통과 스텝이 1~5/97 꼴로 직전 부팅 줄에 걸린 TC 이고, CHECK 는 전부 부팅 줄만 봄. 수정 전후 로드 결과로 태그 말고 스텝·자극·설정이 그대로인지 비교함(53개 TC).
- harness/verdict.py: TC209(프레임 드롭), TC224(금지 16종: POWER LOSS, Kernel panic, WATCHDOG 등)는 ABSENT 가 종료 구간도 봐야 해서, 버린 줄을 그냥 버리면 감시 구간이 줄어듦. _drop_before_last_boot() 가 떼어낸 줄을 돌려주게 하고, _run_tc_body 가 그 줄들에 ABSENT 만 따로 훑게 함. CHECK 는 여전히 새 부팅 줄만 봄. buf_trim 이벤트 형식은 그대로(dropped=줄 수). 태그 없는 TC 는 동작 변화 없음. 먼저 태그를 단 TC016/040/226/228/229 는 ABSENT 가 없어 결과 변화 없음.
- 검증(장비에 보낸 것 없음, scratchpad replay4.py): 11/29 이후 실행에서 태그 단 17개 TC 를 태그 없음/있음으로 재판정.
  - 직전 부팅 줄 매칭: 태그 없음 126건 -> 태그 있음 0건.
  - ABSENT: TC224 실제 실패 2건이 태그 있어도 그대로 잡힘. 새 부팅 시작 1초 전에 가짜 `POWER LOSS` 줄을 넣으면 94건 모두 태그 유무와 상관없이 잡힘.
  - 통과 -> 실패로 바뀐 것은 TC040 5건, TC006 1건, TC209 1건, TC226 5건. 전부 당시 다음 TC 가 전원을 꺼서 새 부팅 로그가 제한시간 전에 끊긴 경우라 재판정으로는 판단 불가(실기에서는 그 줄을 기다림). TC040 은 위 항목의 부팅 단위 집계로 따로 확인.
- 남은 것: TC007, TC013(부팅 줄과 종료 줄을 한 TC 에서 같이 봄)은 스텝 단위 지정이 필요해 안 건드림. 실기에서는 아직 안 돌림.
- 백업: automation/backups/fresh_boot_20261207b/verdict.py, spec_v2.xlsx.bak_20261207_freshboot3

## 2026-12-07 스텝 단위 fresh_boot:N 추가 (TC007, TC013~015)
- TC007(MICOM_INFO + MICOM_ACC_CHANGE), TC013~015(RECORD ON + RECORD OFF)는 step1 이 부팅 줄, step2 가 종료 줄이라 TC 단위 태그를 못 씀.
- harness/verdict.py: TAG `fresh_boot:1`(여러 스텝은 `fresh_boot:1+3`) 지원. 버퍼는 안 자르고, 적힌 스텝만 마지막 `Loader Start` 앞 줄을 건너뛰고 찾음(_fresh_boot_steps, _last_boot_index, _await_one/_await_many 의 skip 인자). ABSENT 는 전체를 그대로 봄. 건너뛴 줄이 있으면 buf_trim 이벤트에 steps=[번호] 를 붙여 남김. 번호가 숫자가 아니면 그 TC 실행 때 예외가 남. 태그 없는 TC 와 기존 `fresh_boot` TC 는 동작 변화 없음.
- spec_v2.xlsx: TC007, TC013, TC014, TC015 의 TAG 에 fresh_boot:1 추가, ACTION 행 비고에 사유 기록. TC014/015 step1 은 점검 기간에 걸린 적은 없지만 TC013 과 같은 구조라 같이 붙임. 태그 말고 스텝·자극·설정이 그대로인지 수정 전후 로드 결과로 비교함(53개 TC).
- 검증(장비에 보낸 것 없음, scratchpad replay5.py): 11/29 이후 실행 재판정.
  - step1 이 직전 부팅 줄에 걸린 건수: TC007 2 -> 0, TC013 1 -> 0, TC014/015 0 -> 0.
  - step2(종료 줄)가 걸린 줄은 태그 전후가 같음(TC007 98, TC013 93+2, TC014 94+4, TC015 90+8). 통과 -> 실패로 바뀐 건 없음.
  - 종료 줄만 보는 TC003/011/019 와 먼저 태그를 단 TC001/209/224/229 는 이 수정 전후 결과가 같음.
- 태그 현황: fresh_boot 17개(TC001, 002, 004, 006, 008, 009, 010, 012, 016, 039, 040, 041, 209, 224, 226, 228, 229), fresh_boot:1 4개(TC007, 013, 014, 015).
- 한계: 실기에서는 아직 안 돌림.
- 백업: automation/backups/fresh_boot_20261207c/verdict.py, spec_v2.xlsx.bak_20261207_freshboot4

## 2026-12-08 12/7 18:59 ~ 12/8 08:36 실행(7회 x 3대) 결과와 TC006/TC228 수정
- fresh_boot 실기 확인: buf_trim 이 태그 단 21개 TC x 3대 x 7회 = 441건 모두 찍힘. TC229 21/21 통과(12/6~7 은 6건 중 4건 실패).
- 실패 정리 (TC030, TC225 skip 과 `Reboot failed -- System halted` 는 기존에 알던 항목):
  - crx3212 TC209 7/7, TC232 7/7: 장비 CAM5(ch4, 디코더 chip 1 ch00) 영상 입력이 없음. 12/7 15:26 부팅까지는 `video in ch00 chip 1` / `video locked` 가 나왔고, 16:20경 `video unstable ch00 chip 1` 이 수 초 간격으로 반복되다가, 17:14 이후 로그에서는 계속 vloss=Y, 부팅 때 `video in ch00 chip 1` 이 안 나옴. 커널 디코더 드라이버 단계라 하네스·TC 문제 아님. 카메라/케이블 확인 필요. BSD ch4 통계는 total 0, ch3 는 정상.
  - vmc8pro TC006 1/7 (12/7 23:02): FW 는 정상 출력. 줄이 `(micom) ig` / `nition NET_IGNITION_INIT -> NET_IGNITION_ON [10000000]` 둘로 갈림. 장비가 줄 중간에서 0.2초 멈췄고, 상시 로그 프로그램이 줄바꿈 없이 0.15초(PARTIAL_FLUSH_S) 멈춘 버퍼를 한 줄로 내보내서 생김. 12/3 crx3212 TC228 step3 줄 끊김도 같은 모양.
  - crx3212 TC228 1/7 (12/8 04:16): `The setup of the ML-engine is complete` ~ `ADAS test mode enabled` 6줄이 UART 로그에서 통째로 빠짐. ADAS 는 정상(READY, 통계 5fps). 원인은 못 좁힘.
  - crx3212 TC224 1/7 (12/8 04:10): 종료 구간에 `USR_PROC_RECV_DATA_CAPTURE fail`. 12/3 부터 crx3212 에서만 실행당 4~38건 나오던 문구이고, TC224 구간에 걸릴 때만 실패로 잡힘. 버린 줄(직전 부팅 종료 구간)에서 잡힌 것이라 ABSENT 가 버린 줄도 보는 수정이 실기에서 동작함.
- spec_v2.xlsx 수정:
  - TC006 step1 VALUE: `(micom) ignition NET_IGNITION_INIT -> NET_IGNITION_ON [` -> `NET_IGNITION_INIT -> NET_IGNITION_ON [`. 종료 때의 `NET_IGNITION_ON -> NET_IGNITION_OFF` 줄에는 안 걸림.
  - TC228 step1: MATCH CONTAINS -> REGEX, VALUE `adas initialized, ver: CHI_DA_DT0_1\.1\.0|dta_adas_version : CHI_DA_DT0_1\.1\.0`. 12/7~8 밤 BOOT 까지 간 1,189 부팅 모두 두 줄 중 하나는 있음(원래 줄만은 crx3212 8건, 대체 줄만은 vmc8pro 17건·trx3208 20건 빠짐).
  - 수정 전후 로드 결과 비교: 이 두 스텝 말고 변화 없음(53개 TC). 매칭은 실제 로그 줄로 확인.
- 안 고친 것: 반쪽 줄 문제의 근본 수정(출처 태그로 시작하는 버퍼는 반쪽으로 내보내지 않기)은 상시 로그 프로그램(continuous_log.py, 11/25 부터 실행 중) 재시작이 필요해 보류. TC006 문자열 안에서 줄이 갈리면 여전히 실패함.
- 실행 시간: 한 번에 약 116분(12/6~7 은 약 90분). 원인은 따로 안 봄.
- 백업: spec_v2.xlsx.bak_20261208_tc006_tc228

## 2026-12-08 TC234~236 추가 (Jira 완료 일감 TC 후보 점검에서 나온 3건)
- 출처: 매일 12:00 도는 TC 후보 점검(Claude_TcCandidateDaily) 12/8 리포트의 "TC 추가 후보" 3건. 사용자 승인("추가하자").
- spec_v2.xlsx SPEC 에 12행 추가(TC234~236). 기존 TC 는 안 건드림. 로드 결과 TC 56개.
  - **TC234** [CRX3212-620] SATA 1.5Gbps, PRODUCT CRX,TRX,VMC: ACC_CYCLE -> CHECK `ata1: FORCE: PHY spd limit set to 1.5Gbps` / `ata1: SATA link up 1.5 Gbps` / `LBA48 NCQ (depth 32)` -> ABSENT `SATA link up 3.0 Gbps`. 문구는 12/8 랙 3대 RC11 실측. cmdline 은 랙 env 에 옛 `libata.force=3.0Gbps,noncq` 가 앞에 남아 있어 판정에 안 씀.
  - **TC235** [XVM-294] eth1·DHCP 기본 비활성, PRODUCT XVM: ACC_CYCLE -> CHECK `Starting DHCP server: SKIP` -> ABSENT `NETDEV_UP): eth1`. XVM508 상시 로그 부팅 1,042회 기준 수정 FW 843회/수정 전 199회가 정확히 갈림. `Starting DHCP server: OK` 는 어느 FW 에도 없어 안 씀. SHELL 확인(ip addr/dhcpd/route)은 실기 확인 전이라 뺌.
  - **TC236** [CRX3212-635] ECALL 통지 OFF + T-REMOCON 통지 ON, PRODUCT TRX: SETTING `+NET_UPLOAD_NOTIFY_ECALL=0`, `+NET_UPLOAD_NOTIFY_SP_REMOCON=1` -> HARD_REBOOT(TC231 과 같은 이유) -> CHECK `UploadNotify (0000/400000000)`. 기대값은 Jira 댓글·TC_자료 실측(0/1/0 -> `... status(0000)`). 수정 전은 마스크 줄 없음. `[UPLOAD NOTIFY]` 줄은 랙 UART 에서 끊긴 적이 있어 안 씀. GEOFENCE 는 안 건드림.
  - 세 TC 모두 TAG 에 fresh_boot.
- 검증(장비에 보낸 것 없음, OfflineDut + FileLogSource, scratchpad verify_tc234_236.py): 7건 모두 기대대로.
  - TC234: TRX·VMC 12/8 06:38 uart.log PASS / 링크 줄을 수정 전 실측 문자열로 바꾼 로그 FAIL(step2 미검출 + ABSENT).
  - TC235: XVM508_1.1.0.RC3 부팅 구간 PASS / XVM508-1.0.1 부팅 구간 FAIL(step1 미검출 + ABSENT). 상시 로그에 ACC 자극 줄이 없어 부팅 앞에 앵커 줄만 넣음.
  - TC236: 랙 TRX 실제 로그(평소 설정 1/0/1) FAIL / 마스크 줄을 0/1/0 실측값으로 바꾼 로그 PASS. 오프라인이라 SETTING 은 건너뜀.
- 실기 미확인: TC236 SETTING 적용(`+` 키 추가 포함)·원복, 세 TC 의 실제 실행.
- 주의: 12/8 기준 랙 XVM508 마지막 부팅이 XVM508-1.0.1(수정 전)이라 TC235 는 지금 돌리면 FAIL 이 정상.
- 12/8 09:51 시작 TRX/VMC 실행 중에 반영함. spec 은 pytest 수집 때 한 번만 읽어서(conftest.py pytest_generate_tests) 그 실행에는 안 들어가고 다음 실행부터 적용.
- 백업: spec_v2.xlsx.bak_20261208_tc234_236
## 2026-12-09 상시 로그 latest.txt 삭제로 3대 "셸 응답 없음" - 하네스 쪽 대비

- 증상: 12/9 00:38 실행부터 vmc8pro/xvm508(그리고 trx3208)이 TC 를 하나도 못 돌리고 3분 만에 끝남(`셸 응답 없음 (180s, 상태 IDLE)`, 실행 폴더 uart.log 0바이트).
- 원인: crx-continuous/continuous_log.py 의 prune_old_logs 가 날짜 폴더 이름(상시 프로그램을 띄운 날 = 2026-11-25)만 보고 14일 지난 폴더를 지움. 12/9 00:27 에 그 폴더를 지우려다 열려 있는 로그 파일만 남고 latest.txt 와 지난 uart*.log 가 지워짐. 하네스는 latest.txt 로 로그 파일을 찾으므로 아무 줄도 못 읽음. crx3212 는 폴더가 2026-12-07 이라 이번엔 무사(12/21 에 같은 일이 생김).
- 수정: harness/logsource.py DaemonLogSource._resolve_latest - latest.txt 가 없으면 그 폴더에서 가장 최근에 바뀐 *.log 를 씀. 백업 automation/backups/latest_fallback_20261209. 4대 경로 확인은 직접 호출로 함, 실기 실행은 아직.
- 안 고친 것: continuous_log.py 의 정리 로직(상시 프로그램 재시작 필요), latest.txt 를 보는 다른 도구(monitor.py, scan.py, report.py, catalog.py).
- 별개: trx3208 은 12/8 16:59 실행이 ACC OFF 직후 중단(KeyboardInterrupt)돼 꺼진 채로 남아 17:00 실행부터 응답 없음.

## 2026-12-09 실행 시작 때 꺼진 ACC 켜기 (trx3208 매번 180초 실패)

- 증상: trx3208 이 12/8 17:00 실행부터 매번 시작 180초 만에 `셸 응답 없음`.
- 원인: 12/8 16:59 실행이 ACC 를 끈 직후(17:00:21) 중단돼 PDU CH6 가 꺼진 채로 남음(12/9 11:06 PDU 상태로 확인). 세션 시작의 recover_leftover_settings 가 전원 확인 없이 로그인부터 180초 기다림.
- 수정: conftest.py dut fixture - 자극 모드에서 자기 PDU 채널이 꺼져 있으면 켜고 boot_done_pattern 을 boot_timeout_s 동안 기다린 뒤 진행. 부팅 확인 실패면 그 DUT 실행을 접음. 백업 automation/backups/acc_on_at_start_20261209. 컴파일만 확인, 실기 미확인.

## 2026-12-09 상시 로그 프로그램 보관 정리 로직 수정·재시작 (crx-continuous)

- continuous_log.py prune_old_logs: 지금 쓰고 있는 폴더(active_dir)는 안 지움. 폴더 나이는 이름이 아니라 폴더 안 마지막 쓰기 시각으로 판단. 백업 crx-continuous/backups/prune_active_20261209. 임시 폴더로 시험(쓰는 폴더·어제까지 쓴 옛 이름 폴더 유지, 20일 전 폴더만 삭제, captures 유지).
- web_view.py(8778) 에도 latest.txt 없을 때 최신 *.log 로 대체(백업 crx-continuous/backups/latest_fallback_20261209), 뷰어만 재시작.
- 11:18 상시 로그 프로그램 4개 재시작(사용자 지시, 11:01 하네스 실행은 11:17:56 에 중단됨). 새 기록 위치 continuous/2026-12-09/uart.log. 옛 폴더(2026-11-25, crx3212 2026-12-07)는 그대로 남음 - 마지막 쓰기 기준으로 12/23 이후 정리 대상.
- 재시작 직후 PDU: CH5(XVM508 ACC) 꺼짐 - 중단된 실행이 ACC 사이클 중이었던 것으로 보임. 다음 실행 시작 때 conftest 가 켬. CH6(TRX3208) 은 켜져 있음.

## 2026-12-10 설정 cp 글자 빠짐 대비 + 상시 로그 송신 나눠 보내기

- 12/9 11:01 ~ 12/10 08:13 반복 실행 실패 정리
  - trx3208 TC013 (12/10 06:35), crx3212 TC230 (12/9 12:59): "적용 직후 값이 안 바뀜". 장비 `ttyS0: 1 input overrun` 직후 보낸 `cp /tmp/harness_set.ini /mnt/user0/config/setting.ini` 가 `.../seting.ini`, `.../setng.ini` 로 도착. cp 는 엉뚱한 새 파일을 만들고 rc=0.
  - 같은 글자 빠짐이 11/26~12/10 쓰기 명령(cp/rm/md5sum)에서 약 20건. 원복 cp 는 md5 확인·재시도가 있어 실패로 안 이어졌지만, 장비에 엉뚱한 이름 파일이 남았을 수 있음(아래).
  - xvm508 TC003/TC011 (12/9 11:01, 11:25): FW 종료 멈춤(network 53초 대기, SHUTDOWN 없음). 11:25 실행 종료 멈춤 12/40, 13:32 이후 8회 실행은 0.
  - vmc8pro TC003 (12/9 11:01): ACC 끈 1.4초 뒤 ACC Detect. xvm508 하네스가 CH5 를 켠 시각과 0.55초 차이. 11/25 이후 ACC 약 11,500회 중 1건. 원인 미확정.
  - trx3208 TC018 (12/9 15:38): PDU 서버(8767) 응답 없음, 3회 재시도 모두 타임아웃. 단발.
  - crx3212 TC034 (12/9 20:33): 부팅 후 Password 프롬프트에서 셸 프롬프트가 59초 뒤에 나옴 -> 60초 셸 응답 없음. 단발, 원인 미확정.
  - xvm508 TC012 (12/9 18:02) TC 끝난 뒤 오류: 종료 중 커널 WARNING workqueue.c:1679 + Call trace. 11/30 trx 와 같은 계열.
  - "Reboot failed -- System halted" TC 끝난 뒤 오류(매 회차 vmc 4, trx 9, crx 5): 11/27 보류 항목 그대로. 안 바꿈.
- 수정 1 (harness/dut.py): _setting_set/_setting_add 가 cp 뒤 설정 파일을 다시 읽어 값·줄 수를 확인(_check_written). 안 맞으면 처음부터 한 번 다시. 백업 automation/backups/cp_verify_20261210. 가짜 셸 시험 5경우 통과(정상, cp 1회 깨짐 -> 재시도 성공, 2회 깨짐 -> SettingError, 키 추가 정상/1회 깨짐). 실기 미확인.
- 수정 2 (crx-continuous/logsource.py): SerialLogSource.write 가 16바이트씩 10ms 간격으로 보냄(TX_CHUNK/TX_GAP_S). 271자 명령 0.17초. 가짜 포트로 바이트 동일 확인. 백업 crx-continuous/backups/tx_pacing_20261210. 08:35 상시 로그 4개 재시작(하네스 안 도는 중 확인 후). overrun 이 실제로 줄었는지는 다음 실행 로그로 확인 필요.
- 장비에 남았을 수 있는 파일(에코 기준, 안 지움): vmc8pro config/seting.ini, config/setting.ininc, /mnt/user0/settingharness_bak, /mnt/user0/confetting.ini / trx3208 config/seting.ini, config/set.ini, config/set, config/setting.ininc, /mnt/user0/configting.ini, /mnt/user0/settinarness_bak, /mnt/user0/setting.ini. / crx3212 config/seting.ini, config/setng.ini, config/i.
- 08:45 정리(사용자 승인): ls 로 확인하니 실제 남은 건 trx3208 /mnt/user0/config/seting.ini, crx3212 /mnt/user0/config/setng.ini 두 개뿐. 둘만 rm. setting.ini md5 전후 동일(trx e0323cec..., crx 54ac5b2c...). vmc8pro 는 해당 파일 없음. setting.ini.bak525/bak650/bak_aich/bak_wifi 는 사람이 만든 백업이라 그대로 둠.

## 2026-12-14 실행(08:49) 분석 + crx3212 상시 로그 일시정지 4일 + 나눠 보내기 끔

- 결과: xvm508 37 passed / 2 failed(TC003, TC011 - FW 종료 멈춤 22/40회, SHUTDOWN 18/40). vmc8pro 46 passed / 0 failed. trx3208 51 passed / 0 failed. crx3212 0 TC(아래).
- crx3212: 12/10 10:18:24 에 dut_CRX.pause_request 가 만들어지고 10:19:54 부터 CoTerm 이 COM41 을 열고 있었음. 상시 로그는 포트를 내놓고 대기. 그 뒤 실행 4번(12/10 14:38, 16:54, 12/11 09:58, 12/14 08:49)이 crx3212 만 "셸 응답 없음 (180s)" 로 TC 0개. 누가 요청했는지는 기록 없음.
  - 조치(사용자 승인): CoTerm COM41 닫음, pause_request 삭제. 10:02 부터 로그 정상.
  - 수정 (harness/logsource.py): DaemonLogSource.start 가 dut_*.pause_request / dut_*.paused 가 있으면 바로 DaemonUnavailable(요청 시각 포함) -> 그 DUT skip. 표시 파일은 지우지 않음. 백업 automation/backups/pause_check_20261214. 임시 폴더 시험 통과, 실기 미확인.
- 12/10 수정 확인
  - cp 뒤 확인(_check_written): 이번 실행에서 걸린 경우 없음(경고 0). 설정 TC 실패 0.
  - 나눠 보내기(16B/10ms): 효과 없고 오히려 나빠짐. 쓰기 명령 글자 빠짐이 11/20~12/10 약 20건/36,910명령(0.05%) -> 12/10 08:45~12/14 6건/1,510명령(0.4%). 빠진 자리가 줄의 78~79번째 바이트로 몰림(setting.ini.rness_bak 3건, setng.ini 2건, set.ini 1건). 이 기간 `input overrun` 줄은 0. 원인 미확정.
  - 조치 (crx-continuous/logsource.py): TX_CHUNK=0 으로 끔(한 번에 보냄). 10:51 로거 4개 재시작, 10:51:19~10:52:15 로그 공백.
- vmc8pro TC233 TC 끝난 뒤 오류의 Call trace: cfg80211 regdb_fw_cb 의 커널 WARNING. 종료 구간(부팅 후 76초)에 1번. 12/3~12/14 실행 로그(4대 약 5,900부팅)에서 이 1건뿐이다. 매 부팅마다 54~69번 나오는 Call trace 는 TP2802(`__might_sleep`, KI-001)이고 regdb 가 아니다. 드문 건이라 known_issues 에 넣지 않음(계속 검출).
- 감시 메모: 관리자 권한 터미널에서 띄운 run_all 은 명령줄이 안 읽혀 프로세스로는 실행 여부를 못 봄. summary.txt 생성과 dut_*.lock 으로 판단할 것.

## 2026-12-14 쓰기 명령 길이 검사 + Reboot failed 제외(KI-004)

- 백업: automation/backups/guard_ki_20261214 (dut.py, test_spec.py, conftest.py, scan.py, report.py, known_issues.yaml)
- 수정 1 (harness/dut.py): `shell_guarded()` 추가. 파일을 만들거나 지우는 설정 명령 8곳(cp tmp->설정, rm tmp, 백업 cp, md5 기록, 백업·md5 rm, 원복 cp)에 적용.
  - 장비로 보내는 꼴: `set -- '명령' 4821; if [ ${#1}$2 = <길이>4821 ]; then eval "$1"; else (exit 97); fi`
  - 글자가 빠지면 길이가 달라 실행되지 않고 rc=97 -> 최대 3번 다시 보냄. 꼬리표는 매번 바뀌어서 앞 명령의 $1 이 남아 있어도 실행되지 않음.
  - 세션에서 처음 쓸 때 장비 셸이 이 꼴을 처리하는지 확인(`_guard_probe`: 맞는 길이는 실행, 틀린 길이는 rc 97). 다르면 그 세션은 예전 방식으로 보냄.
  - 작은따옴표가 든 명령(awk)은 감싸지 않음. 임시 파일을 만드는 awk 는 기존처럼 다시 읽어서 확인.
  - 시험: Git 의 sh 로 감싼 줄에서 글자 1개·연속 2개 빠짐 223가지 전수 -> 엉뚱한 파일 0건(정상 실행 23, 실행 안 됨 199, 실행 없이 rc=0 1건 = `eval "$1"` 의 `$1` 통째 빠짐. 뒤의 다시 읽기·md5 확인이 걸러냄). 가짜 셸 6경우 통과(정상, 1회·2회 빠짐 후 성공, 계속 빠짐 -> SettingError·파일 그대로, 장비가 못 쓰는 경우 예전 방식, 작은따옴표 명령).
  - 실기 확인(12/14 16:41, 14:34 실행 끝난 뒤, 사용자 승인): 4대 모두 맞는 길이는 실행(rc 0, 출력 있음), 틀린 길이와 글자 하나 빠진 명령은 rc 97 로 실행 안 됨. 보낸 건 echo 뿐.
  - 한계: 하네스 실행 안에서의 동작(shell_guarded 경로, 재전송 경고)은 다음 실행에서 확인. cp 뒤 확인(_check_written)과 md5 재시도는 그대로 둠.
  - 남은 파일 확인(같은 때): 4대의 /mnt/user0/config, /mnt/user0, /tmp 를 ls. 12/10~12/14 에코에 보였던 setng.ini, set.ini, setting.ini.rness_bak 은 실제로는 없음. 지운 것 없음. 사람이 만든 setting.ini.bak* 만 있음(그대로 둠).
- 수정 2 (harness/known.py 신규, test_spec.py, conftest.py, harness/scan.py): known_issues 항목에 `only`(그 금지 패턴 검출만 제외) / `before` / `after`(문맥 줄 수) 를 쓸 수 있게 함. 안 쓰면 예전과 같음(앞 5줄, 뒤 40줄, 모든 금지 패턴).
- 수정 3 (config/known_issues.yaml): KI-004. `reboot: Restarting system` 바로 뒤(3줄 이내)의 `Reboot failed -- System halted` 만 제외.
  - 근거: 12/3~12/14 실행 로그에서 1,353건 전부 그 자리. 다른 자리 0건. 셸 reboot 마다 나오고 3~5초 뒤 정상 부팅.
  - panic 뒤의 Reboot failed, 같은 구간의 Call trace 는 그대로 검출. 정상 동작 여부는 개발자 확인 전(미등록).
- 수정 4 (harness/report.py): summary.txt 에 "reboot 뒤 Reboot failed N회 / 셸 reboot N회" 줄 추가(제외해도 횟수는 보이게).
- 검증: 12/14 08:49 로그 재생 -> vmc 검출 12 -> 1(regdb Call trace 만 남음), trx 22 -> 0, xvm 0 -> 0, crx(12/10 06:13) 10 -> 0. KI-001/003 제외 건수는 옛 규칙과 같음. 지어낸 panic 은 4종 모두 검출. 요약 줄은 vmc 사본으로 "11회 / 11회" 확인. pytest 는 안 돌림(py_compile 만).
- 실행 확인(12/14 16:52 ~ 12/15 07:27, 7회 x 4대, 새 코드): "TC 끝난 뒤 오류" 0건(그 전 2회는 trx 9, crx 5, vmc 4). summary 에 "reboot 뒤 Reboot failed 21회 / 셸 reboot 21회" 식으로 찍힘. 감싼 cp/rm/md5 기록이 장비에서 rc 0 으로 실행되는 것을 uart.log 에코로 확인(trx3208 12/15 06:25).
- TC(spec_v2.xlsx)는 안 고침. 12/3 이후 135회 실행의 통과 아닌 결과를 전부 봤는데 12/8 수정 뒤 남은 것은 FW(xvm508 TC003/TC011 종료 멈춤), 장비(crx3212 CAM5 영상 없음 -> TC209/TC232), 단발(로그인 지연, PDU 타임아웃), 글자 빠짐(TC013/TC230/TC231, 하네스에서 조치)이고 판정 기준이 틀린 TC 는 없었음.

## 2026-12-15 밤 실행(12/14 16:52 ~ 12/15 07:27, 7회) 분석 + 읽기 명령 길이 검사 + 로그인 재시도

- 결과: 28건(7회 x 4대) 중 TC 실패 2, 장비오류 1. vmc8pro·crx3212 는 7회 모두 실패 0.
  - xvm508 TC011 (12/14 16:52): FW 종료 멈춤. 이 실행 7/40회. 같은 실행 TC002 에서 dvr_app SEGV 1회(return code 255).
  - xvm508 TC003 장비오류 (12/14 23:13): 부팅 45~60초에 Login incorrect 3번, 67초에 같은 비밀번호로 로그인됨. 하네스는 2번째에서 포기. 원인 미확정.
  - trx3208 TC041 (12/15 06:26): 설정 읽기 awk 의 `{sec=$0` 가 `{s=$0` 로 도착(바로 앞 줄 `ttyS0: 1 input overrun(s)`). awk 가 rc 0 으로 끝나고 HVAL 줄이 없어 하네스가 "키 없음([])" 으로 읽음 -> "적용 직후 MAIN_STORAGE_TYPE 값이 []". 원복은 정상.
  - 같은 trx3208 실행: HC died 5회(TC230~236), dvr_app SEGV 1회(07:24 TC236). 판정에는 안 걸림. 원인 안 봄.
- 백업: automation/backups/guard_read_20261215/dut.py
- 수정 1 (harness/dut.py): 길이 검사를 읽는 명령에도 적용. `_guard_wrap` 이 명령 안의 작은따옴표를 `'\''` 로 바꿔 넣음. `_setting_read`, `_add_anchor`, `_line_count`, `_md5`, 백업 `ls`, `cat bak.md5`, 임시 파일 만드는 awk 가 `shell_guarded` 로 나감. `_guard_probe` 에 따옴표 든 명령 확인 1개 추가(안 되면 그 세션은 예전 방식).
  - 시험(Git sh + awk, 읽기 명령에서 글자 1개 빠짐 전수): 감싸지 않으면 211가지 중 37가지가 "rc 0 인데 틀린 값"(키 없음 32, 빈 값 4, 다른 값 1). 감싸면 305가지 중 1가지.
- 수정 2 (harness/dut.py `_verify_settings`): 값이 기대와 다르면 한 번 더 읽고, 두 번 다 다를 때만 실패. 위 남은 1가지 대비.
- 수정 3 (harness/dut.py `ensure_login`): Login incorrect 허용 2회 -> 4회.
- 검증: 진짜 sh 를 가짜 장비로 쓴 시험 7항목 통과(probe, 감싼 읽기, TC041 꼴 재현 -> 막고 다시 보내 정확한 값, 쓰기 전체 흐름, 재확인 2경우, 따옴표 probe 실패 시 예전 방식). py_compile 통과. 실기 미확인(수정 때 07:28 실행이 도는 중이라 장비에 안 보냄).

## 2026-12-15 FW 쪽 현상 분석 (하네스 수정 없음, 12/3~12/15 실행 로그 기준)

- xvm508 종료 멈춤 (1.1.0.RC3): 12/8 이후 ACC OFF 종료 1,120회 중 148회 (`wait network` 40초 넘고 SHUTDOWN 없음 기준). 하네스 집계 150회에는 종료 중 SEGV 2건이 들어 있음.
  - 조건은 11/26 초안(2e8a59_261120 / RC2.A6)과 같음: DMS7 웹소켓 부팅에서 `Websocket API Request >>>>> : UploadEvent(n)` 뒤, `CWebSocket send seq(n) ... +` 전에 ACC OFF. 멈춤 148건 전부 이 상태(같은 상태의 정상 1, SEGV 2).
  - 웹소켓 부팅 263회 중 148회(56%) 멈춤, 웹소켓 미사용 857회 중 0회. `UploadEvent` 전송 시작 후 13회, 남은 요청 없음 98회는 전부 정상.
  - 멈춘 쪽 순서: `=== NetApp Off ====` -> `(dms4:WS) cancel net stop, 0, 0, 1` -> `websocket thread exit` 뒤 `(dms4:uploader) upload exit done` 이 안 나옴. dvr_app 은 `wait network (53 sec)` 까지 세다가 SHUTDOWN 없이 전원 차단. 다음 부팅에 `AVFILE3: recovering journal` (147/147, 정상 뒤 0/966).
  - 웹소켓 접속은 08~19시대에만 있었고 멈춤도 그 시간대뿐. 접속 방식이 무엇으로 정해지는지는 모름(서버 쪽 조건으로 추정, 미확인).
- dvr_app SEGV: 4대 합쳐 9회, 전부 종료 중(ACC OFF 6, 셸 reboot 3). 판정에는 TC223 구간에 걸릴 때만 잡힘.
  - 영상 콜백 6회: `CNvtAgent::vencThread -> newVideoData -> CNvtMaster::on_new_video_data -> CPipeLineVideoEnc::OnNewVideo`. `(encode) EndT IPipeLine_CleanUp()` 직후. xvm508 12/8 17:49, 12/14 16:54, 12/15 01:42 / vmc8pro 12/8 08:19, 12/14 22:02 / crx3212 12/9 13:46.
  - `CAudioHandle::OnNewBuffer` 1회(trx3208 12/15 07:24), `CMicomThread` 소멸자 1회(vmc8pro 12/10 01:41), 백트레이스가 다른 로그와 섞여 못 읽은 것 1회(trx3208 12/3 15:54).
- 위 두 건 개발자 전달 초안(미게시): `\\fs2\TEAM_ds1\FW팀\박상진\에이징랙\XVM508\2026-12-15_1.1.0.RC3_웹소켓_종료멈춤`, `...\공통\2026-12-15_RC11_RC3_종료중_dvr_app_SEGV_XVM508_VMC8PRO_TRX3208_CRX3212`.
- USB 호스트 죽음(`xhci-hcd 2f0580000.u3hst: HC died`): vmc8pro 34/2,039부팅, trx3208 63/2,277, crx3212 30/2,278. vmc·trx 는 전부 부팅 후 47~58초. 직전에 `xHCI host not responding to stop endpoint command`, 직후 `rtk_btusb ... err -19`, ble 의 hci 명령 실패. 11/25 에 본 것과 같은 현상(그때는 rtk_btusb Oops 패닉까지 감). 이번 기간 패닉까지 간 것은 없음. xvm508 은 8회이고 시점이 다름(68~3,244초).

## 2026-12-15 SEGV 공통 금지 패턴 + 로거 남은 lock 정리

- `config/forbidden.yaml` 에 `SEGV: pid is` 추가. TC223 은 자기 ACC 사이클 구간만 봐서 12/3~12/15 의 9건 대부분이 판정에 안 잡혔음. 이제 어느 TC 구간에서 나든 그 TC 가 실패로 잡힘.
  - 기존 로그 재확인: 11월~12/15 실행 493개에서 14줄(dvr_app 13, ADAS 1), 전부 실제 크래시. SEGV 가 없던 실행은 검출 0.
  - FW 가 고쳐지기 전까지는 12일에 9번꼴로 실패가 찍힘(알려진 항목으로 빼지 않음, 초안은 fs2 에이징랙 `공통\2026-12-15_RC11_RC3_종료중_dvr_app_SEGV_...`).
- crx-continuous `continuous_log.py`: 로거가 시작할 때 남아 있는 `dut_<제품>.lock` 을 지움. 12/15 08:33 PC 재시작으로 07:28 실행이 중간에 끊기면서 lock 4개가 남아 "실행 중"처럼 보였음. 남은 4개는 손으로 지움(로거 재시작 전까지는 옛 코드로 돎).
- 07:28 실행은 summary 없이 끊김(4대 08:22~08:33 까지 기록). `d8799bb` 의 읽기 길이 검사·설정 재확인·로그인 4회는 아직 실행으로 확인 안 됨.
- 백업: `automation/backups/forbidden_segv_20261215`, crx-continuous `backups/stale_lock_20261215`. py_compile 통과, pytest 는 안 돌림.

## 2026-12-16 ACC OFF 무반응 때 한 번 다시 끄기

- 12/15 11:39, 19:07 실행 확인. 실패는 xvm508 TC011(11:39, 웹소켓 종료 멈춤 11/40회의 결과, 19:07 실행은 멈춤 0회)과 vmc8pro TC146 장비오류(19:07) 2건. SEGV 0회, `SEGV: pid is` 패턴 오검출 없음. trx3208 은 11:39:45 에 남은 설정 백업을 찾아 되돌림(`recover_leftover_settings` 실기 확인).
- vmc8pro TC146: 20:13:54 ACC OFF 뒤 `ACC Remove`, `SHUTDOWN` 둘 다 없음. 다음 TC 가 20:17:10 에 다시 끄자 20:17:17 `ACC Remove`, 이후 정상. 12/15 07:28 TC038(219초)과 같은 모양. 12/10 이후 vmc8pro 759회 중 2회, 다른 3대는 120초 넘게 늦은 적 없음. 그 시각 다른 DUT 의 PDU 조작 없음, 되읽기 통과. 릴레이 쪽인지 장비 쪽인지는 로그로 못 가림(CoTerm 에 PDU 명령 기록 없음).
- 수정 (harness/dut.py `acc_cycle`): 둘 다 안 나오면 ACC 를 켜고 2초 뒤 다시 끈 다음 `ACC Remove`(90초), `SHUTDOWN`(150초)을 한 번 더 기다림. 그래도 없으면 예전처럼 InfraError. 15초 시점에는 다시 끄지 않음(`ACC Remove` 는 평소에도 2~59초 늦게 찍히는 사이클이 절반 가까이 됨).
- 기록: `acc_cycle` 이벤트에 `off_retry` 추가(verdict.py). 요약에 "ACC OFF 무반응(다시 끔) N회 / ACC 사이클 N회" 줄, 상세 리포트 TC 항목에도 표시(report.py). 판정에서 빼지 않음.
- 검증: 가짜 장비로 6경우(정상, ACC Remove 만 놓침, 무반응 뒤 재시도 성공, 무반응 2번, 종료 멈춤, 종료 멈춤 strict) 확인. py_compile 통과. 실기 미확인, pytest 는 안 돌림.
- 백업: `automation/backups/acc_off_retry_20261216`.

## 2026-12-16 TC237~TC240 추가 (Jira 완료 일감 대조)

- 검증 댓글을 단 완료 일감(미분류 247건)을 본문·spec·랙 로그·소스와 대조. 초안은 `..\backfill\crx_tc_draft_20261216.md`.
- spec_v2.xlsx SPEC 211~222행 추가(56 -> 60 TC). 모두 ACC_CYCLE + 로그 판정, TAG fresh_boot.
  - TC237 XVM 로그인 프롬프트 `XVM-508 login:` [XVM-16]. 12/14~16 부팅 499/499.
  - TC238 XVM `RecorderFWVersion : XVM508_` [XVM-4, XVM-189]. 490/499, 나머지 9회는 줄 자체가 없음(약 2% 미검출 가능).
  - TC239 XVM BSD LIB `CHI_DB_XT0_1.2.0` + `BSD statistics.. ch3` [XVM-285, XVM-277, XVM-193]. 버전 499/499, 통계는 ACC 112초 이상 켠 부팅 29/29.
  - TC240 CRX `NPOE (skip|hold) RESET_PSE` 있고 `NPOE send RESET_PSE` 없음 [CRX3212-456]. 620/627, 리셋 0회.
- 안 넣은 초안: TC241(PoE 버전 줄, Wi-Fi 커널 메시지가 끼어 93%), TC244(GVALUE 0 설정, 앱이 setting.ini 를 고쳐 쓰는지 미확인).
- 12/16 16:30 읽기 명령으로 실기 확인(XVM508 1.1.0.RC3, VMC8PRO RC11). spec 에는 아직 안 넣음.
  - TC242: ca-bundle.crt 에 emsign 0, Baltimore 0 (인증서 117개). `grep -c` 는 0 일 때 rc=1 이지만 SHELL_CHECK 는 출력만 봄.
  - TC243: `overlay on /etc type overlay (rw,relatime,lowerdir=/etc,upperdir=/tmp/overlayfs/etc/upper/,...)`.
  - TC245: VMC8PRO `/mnt/user0/config/setting.ini` 에 `MODEL=3412` 1줄.
- 검증: harness.spec.load 로 읽어 기존 56 TC 내용 변화 없음 확인, 새 TC 문구를 12/16 08:14 실행 로그에 대입. 실행으로는 미확인, pytest 는 안 돌림.
- 백업: `spec_v2.xlsx.bak_20261216_tc237_240`.

## 2026-12-17 TC242·TC243·TC245 추가, 12/16 17:00~12/17 09:55 실행 8회 확인

- spec_v2.xlsx SPEC 223~229행 추가(60 -> 63 TC). 셋 다 ACC_CYCLE + SHELL_CHECK. 12/16 16:30 읽기 명령으로 실기 확인한 값 그대로.
  - TC242 XVM ca-bundle.crt 에 emsign 0, Baltimore 0 [XVM-278, XVM-316].
  - TC243 XVM `mount | grep ' /etc '` 에 `upperdir=/tmp/overlayfs/etc/upper` [XVM-126].
  - TC245 VMC `/mnt/user0/config/setting.ini` 의 `MODEL=3412` [CRX3212-116].
  - 백업 `spec_v2.xlsx.bak_20261217_tc242_245`. harness.spec.load 로 기존 60 TC 변화 없음 확인. 실행으로는 미확인.
- 실행 8회(run_until, 4대): TC237~TC240 은 8회 모두 통과.
- 실패·검출
  - trx3208 TC146 2회(12/17 00:31, 06:55): 종료 중 `i2c_write i2c#0 iaddr:0x44 write failed!!`. TRX-89 실제 재현.
  - vmc8pro 12/17 01:52 TC014: 종료 중 `SEGV: pid is 594 : name is dvr_app`, 종료 코드 255, 종료 멈춤 1회. `(encode) EndT IPipeLine_CleanUp()` 바로 뒤. 12/15 에 넣은 금지 패턴이 실기에서 처음 검출.
  - crx3212 12/17 02:55 TC223: `reboot: Power down` 1.2초 뒤 `Kernel panic - not syncing: Attempted to kill init!`, 10초 뒤 재부팅. 11/26 초안 건과 같은 모양.
  - xvm508 12/16 21:51 TC034: 오검출. 찾는 줄이 UART 에서 `(IntDelete) ` / `DISK(INT) START OVERWRITE INIT!` 두 줄로 끊김. 장비 동작은 정상.
  - xvm508 12/17 08:22 TC035 끝난 뒤 `Call trace:`: 오검출. KI-003(`worker_enter_idle` WARNING) 인데 머리줄이 24줄 위에 있고(기본 before 5줄) 트레이스 본문은 전원 차단으로 잘림.
  - xvm508 종료 멈춤 6회(12/16 17:00 실행 5회, 12/17 09:02 1회): 전부 `wait network (N sec)` 반복. 4회는 ACC Remove 앞뒤 3초 안에 `UploadEvent` 요청이 보임.
- ACC 조작 무반응
  - `off_retry` 3회 실기 동작, 3회 모두 재시도 뒤 정상: crx3212 12/16 17:12 TC007(169초 무반응, 다시 끄고 2초 뒤 ACC Remove), xvm508 12/16 23:40 TC014(168초), xvm508 12/16 17:21 TC011.
  - xvm508 TC011 은 OFF 무반응이 아님: 17:20:11 `Power down` 뒤 ACC ON 에 부팅이 안 된 상태였고, 재시도의 ON 에서 17:24:26 부팅. 직전 TC010 실패(`Loader Start` 30초 미검출)가 이 건. ON 쪽 재시도는 아직 없음.
  - 12/15 이후 무반응이 vmc8pro, crx3212, xvm508 에서 나옴. 릴레이 쪽인지 장비 쪽인지는 못 가림.
- 디버그 메시지 집계(부팅 약 1,550회): spec 에 없는 TC 후보 3개(저장장치 probe 결과 OK, ADAS state=READY, CRX IP 카메라 ONVIF 연결). 아직 초안 전.

## 2026-12-17 오검출 2건·ACC ON 무반응 수정

- TC034 (spec_v2.xlsx): 찾는 문구 `(IntDelete) DISK(INT) START OVERWRITE INIT!` -> `DISK(INT) START OVERWRITE INIT!`. 12/16 21:51 xvm508 에서 줄이 `(IntDelete) ` 뒤에서 끊겨 900초 미검출. 12/16~17 부팅 1,752회 대입: 예전 문구 1,692회, 새 문구 1,712회.
- KI-003 (config/known_issues.yaml): `before: 30` 추가. WARNING 머리줄이 `Call trace:` 24줄 위에 있어, 전원 차단으로 스택이 잘리면 기본(앞 5줄)으로 못 맞춤(xvm508 12/17 08:22). 8회 실행 로그 대입: 제외 안 된 검출이 xvm508 Call trace 1 -> 0 만 바뀜. crx3212 커널 패닉·Call trace, vmc8pro SEGV 는 그대로 검출.
- ACC ON 재시도 (harness/dut.py `acc_cycle`): 켠 뒤 `Loader Start` 가 30초 안에 없으면 5초 껐다 다시 켜고 한 번 더 기다림. 그래도 없으면 예전처럼 실패.
  - 안 하는 경우: 종료 멈춤 뒤(장비가 안 꺼진 상태), ON 뒤에 로그가 한 줄이라도 온 경우(부팅 중일 수 있음).
  - 근거: 12/16~17 전원 차단 -> Loader Start 간격 1,206회가 12초대 또는 40~55초대(Power down 줄을 놓쳐 40초 더 기다린 경우). ON 뒤 약 4초에 부팅 시작. 예외 2회(xvm508 257초 = TC010, vmc8pro 150초).
  - 기록: `acc_cycle` 이벤트에 `on_retry`(verdict.py), 요약에 "ACC ON 무반응(다시 켬) N회" 줄과 상세 리포트 표시(report.py). 판정에서 빼지 않음.
- 검증: 가짜 장비 5경우(정상, 첫 ON 무반응 뒤 성공, 두 번 다 무반응, Loader Start 줄만 없음, 종료 멈춤 뒤) 통과. py_compile 통과. 요약 출력은 복사본으로 확인. 실기 미확인, pytest 는 안 돌림.
- 적용 시점: 14:24 에 시작한 반복 실행이 도는 중에 고침. 돌고 있던 실행은 예전 코드 그대로이고 다음 실행부터 새 코드.
- 백업: `automation/backups/on_retry_ki003_tc034_20261217` (dut.py, verdict.py, report.py, known_issues.yaml, spec_v2.xlsx).
