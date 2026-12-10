from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from auteur.beginner.server import BeginnerWorkspaceServer
from auteur.beginner.studio_architecture import ArchitectureCandidate
from auteur.host_agent import RESPONSE_SCHEMA

PROJECT = Path('docs/qualification-evidence/p6-book11-series-continuation-20261209/series-project').resolve()
COMMANDS = Path('docs/qualification-evidence/p6-book11-series-continuation-20261209/commands').resolve()
CANVAS = 'rooms-in-common-series'
REQUEST_SHA = '1ec09f956c0c875024f0fadac4433dfb425772771b7e99deb16b896c2d7ceffd'
ARCH = PROJECT / '.auteur/beginner/studio/canvases' / CANVAS / 'architecture'
request = json.loads((ARCH / 'requests' / REQUEST_SHA / 'request.json').read_text(encoding='utf-8'))

nodes = [
 {"id":"local_mystery_engine","title":"Fair bounded local mystery","category":"engine","scope":"series","summary":"Neighbors explain distinct local discrepancies through fair evidence available to the reader. Privacy, partial records, and bounded access resist easy attribution. An answer changes only what the local evidence warrants and keeps the Series open."},
 {"id":"mystery_genre","title":"Fair-play mystery","category":"genre","scope":"series","summary":"Every Book resolves its central local puzzle through evidence available in the story, without making consensual care a villainous act."},
 {"id":"offer_interval_thread","title":"Purpose and interval of care","category":"thread","scope":"series","summary":"Books 1-6 establish that access and care offers are bounded by person, purpose, and interval; an end date does not renew itself. This remains a constraint where relevant without making every later Book repeat a rota or permission puzzle."},
 {"id":"resident_choice_theme","title":"Care with resident-controlled choice","category":"theme","scope":"series","summary":"Shared practices can make care dependable only when affected residents retain choice, private details stay private, and an end date does not renew itself."},
 {"id":"fair_time_clue","title":"Fair, scope-aware clue","category":"trope","scope":"series","summary":"A reader can test what an observation, record, or mechanism establishes and what it cannot establish about a person. Books 7-11 vary the evidence form rather than repeat one count or record puzzle."},
 {"id":"bounded_public_record","title":"Evidence with an explicit scope","category":"trope","scope":"series","summary":"A clue communicates its scope without exposing who acted or why. It may be a record, visible mechanism, version history, or comparison of airflow at permitted public points."},
 {"id":"curious_reader","title":"Curiosity moving toward recognition","category":"reader_experience","scope":"series","summary":"The reader follows a legible local discrepancy through uncertainty and fair comparison to recognition, then sees neighbors preserve tenderness and choice."},
 {"id":"book7_basin_seep","title":"Book 7 rain-basin seep","category":"engine","scope":"book 7","summary":"The Quiet Basin resolves a rain-basin seep through measured water levels and a bounded physical test; inspection permission ends with the inspection."},
 {"id":"book8_machine_cycle","title":"Book 8 machine-cycle discrepancy","category":"engine","scope":"book 8","summary":"The Extra Turn resolves a washer total one cycle above the wash sign-up: the scheduled tub-clean program advances the same machine counter. A visible indicator and dated maintenance notice make the distinction fair; the count does not identify a resident wash."},
 {"id":"service_cycle_clue","title":"Visible maintenance-cycle evidence","category":"structure","scope":"book 8","parent_id":"book8_machine_cycle","summary":"The tub-clean indicator and dated maintenance notice let the reader test whether the extra display count is a machine program rather than a resident wash."},
 {"id":"count_scope_preserves_privacy","title":"A count is not a person","category":"theme","scope":"book 8","parent_id":"book8_machine_cycle","summary":"The display measures machine programs, not residents. The explanation remains useful without names, motives, sign-ins, or surveillance."},
 {"id":"book9_cue_version","title":"Book 9 rehearsal-page version","category":"engine","scope":"book 9","summary":"The Missing Cue resolves a rehearsal cue mismatch through the superseded prompt page and current script without naming the performer or disclosing the private reason. Inez and Nessa choose one dinner."},
 {"id":"book10_sensor_blind_zone","title":"Book 10 landing-sensor blind zone","category":"engine","scope":"book 10","summary":"The Dark Landing resolves a motion-sensor blind zone through one bounded repeat test at the same position. Inez and Nessa share one bounded interview conversation; Nessa's career decision remains open."},
 {"id":"book11_airflow_discrepancy","title":"Book 11 rooftop/courtyard airflow discrepancy","category":"engine","scope":"book 11","summary":"The Courtyard Compass selects a rooftop vane that appears to disagree with a sheltered courtyard ribbon. A neighboring parapet redirects prevailing air into a local rooftop eddy; the question concerns different observation points, not resident behavior."},
 {"id":"book11_airflow_comparison","title":"Book 11 permitted airflow comparison","category":"structure","scope":"book 11","parent_id":"book11_airflow_discrepancy","summary":"Visible comparison at two permitted public locations supports the accepted airflow answer. The exact observation sequence and one-time access decision remain Book-level work; no monitoring duty is implied."},
 {"id":"inez_evidence_practice","title":"Inez checks the scope of evidence","category":"thread","scope":"series","summary":"Across Books 8-11, Inez checks what a count, version mark, sensor test, or airflow observation establishes before attributing a discrepancy to a person. This carries forward as judgment, not a mandatory investigator role."},
 {"id":"nessa_open_career_choice","title":"Nessa's career choice remains hers","category":"thread","scope":"series","summary":"Accepted Book 10 leaves Nessa's possible interview and career choice open. Book 11 keeps that decision separate from its mystery and from any invitation to meet."},
 {"id":"inez_nessa_optional_contact","title":"Inez and Nessa's unpromised contact","category":"thread","scope":"series","summary":"The accepted Books establish one chosen dinner and one bounded conversation. Book 11 may allow one freely chosen meeting that changes their significance without becoming a standing plan, assignment, or pressure on Nessa's career choice."}
]
links = [
 {"id":"engine_uses_mystery","source":"local_mystery_engine","target":"mystery_genre","function":"is structured as"},
 {"id":"engine_tracks_intervals","source":"local_mystery_engine","target":"offer_interval_thread","function":"retains as a constraint where relevant without requiring repetition"},
 {"id":"thread_protects_choice","source":"offer_interval_thread","target":"resident_choice_theme","function":"makes concrete"},
 {"id":"clue_supports_fairness","source":"fair_time_clue","target":"mystery_genre","function":"enables fair inference in"},
 {"id":"record_preserves_privacy","source":"bounded_public_record","target":"resident_choice_theme","function":"states only what evidence establishes"},
 {"id":"engine_builds_curiosity","source":"local_mystery_engine","target":"curious_reader","function":"elicits and resolves curiosity through distinct evidence forms"},
 {"id":"book7_is_local_mystery","source":"local_mystery_engine","target":"book7_basin_seep","function":"takes a measured physical form in"},
 {"id":"book8_is_local_mystery","source":"local_mystery_engine","target":"book8_machine_cycle","function":"takes a machine-cycle form in"},
 {"id":"maintenance_clue_tests_count","source":"service_cycle_clue","target":"book8_machine_cycle","function":"fairly explains the machine-cycle discrepancy in"},
 {"id":"machine_count_not_person","source":"book8_machine_cycle","target":"count_scope_preserves_privacy","function":"is limited by"},
 {"id":"public_label_preserves_privacy","source":"bounded_public_record","target":"count_scope_preserves_privacy","function":"makes the evidence distinction usable through"},
 {"id":"book9_is_local_mystery","source":"local_mystery_engine","target":"book9_cue_version","function":"takes a version-history form in"},
 {"id":"book10_is_local_mystery","source":"local_mystery_engine","target":"book10_sensor_blind_zone","function":"takes a bounded repeat-test form in"},
 {"id":"book11_is_local_mystery","source":"local_mystery_engine","target":"book11_airflow_discrepancy","function":"takes a spatial airflow form in"},
 {"id":"book11_clue_supports_answer","source":"book11_airflow_comparison","target":"book11_airflow_discrepancy","function":"fairly distinguishes local air flows in"},
 {"id":"evidence_practice_informs_engine","source":"inez_evidence_practice","target":"local_mystery_engine","function":"carries forward as a check on attribution across"},
 {"id":"evidence_practice_checks_scope","source":"inez_evidence_practice","target":"bounded_public_record","function":"asks what each clue can establish"},
 {"id":"nessa_choice_not_a_clue","source":"nessa_open_career_choice","target":"book11_airflow_discrepancy","function":"is kept separate from"},
 {"id":"contact_history_book9","source":"inez_nessa_optional_contact","target":"book9_cue_version","function":"begins with one chosen dinner in"},
 {"id":"contact_history_book10","source":"inez_nessa_optional_contact","target":"book10_sensor_blind_zone","function":"continues as one bounded conversation in"},
 {"id":"contact_choice_book11","source":"inez_nessa_optional_contact","target":"book11_airflow_discrepancy","function":"may continue through one freely chosen meeting in"},
 {"id":"contact_preserves_open_choice","source":"inez_nessa_optional_contact","target":"nessa_open_career_choice","function":"does not decide or pressure"}
]
phases = [
 {"id":"discrepancy","title":"A legible local discrepancy","order":1,"scope":"series","genres":[{"genre":"mystery","role":"governing"}],"reader_experience":"Curiosity: a visible object, record, or shared practice invites a precise question.","aesthetic":"Let the reader inspect the relevant evidence; do not imply that different measures are interchangeable.","narrative_function":"Each Book establishes one bounded local mystery with a distinct, readable evidence domain. The Series varies its mechanisms instead of repeating one puzzle format.","transition":"A discrepancy offers more than one plausible explanation without making private life the evidence."},
 {"id":"fair_inquiry","title":"Inquiry within the evidence boundary","order":2,"scope":"series","genres":[{"genre":"mystery","role":"governing"}],"reader_experience":"Unease without easy accusation; the reader tests plausible explanations alongside the neighbors.","aesthetic":"Keep the relevant measurement, record, or version legible; protect identities, schedules, and reasons unnecessary to the inference.","narrative_function":"Neighbors compare what public evidence establishes and what it leaves open. Permission is current and purpose-bound; Nessa's private decision is never inferred from the mystery.","transition":"A fair clue resolves the local question without making consensual care wrongdoing."},
 {"id":"practice_changes","title":"A proportionate answer and chosen response","order":3,"scope":"series","genres":[{"genre":"mystery","role":"governing"}],"reader_experience":"Recognition, followed by tenderness and earned trust.","aesthetic":"Let the answer clarify the local discrepancy; allow relationships to change through specific choices without making those choices public obligations.","narrative_function":"The local answer changes only what the evidence warrants. Neighbors preserve resident choice; accumulated Series meaning informs later Books without imposing a standing role, promise, or ending.","transition":"The local mystery closes while the ongoing Series remains open to a different bounded question."}
]
emotions = [
 {"id":"curiosity","emotion":"surprise","role":"primary","intended_effect":"Invite the reader to ask what a visible local discrepancy actually establishes.","eliciting_condition":"Different public observations, records, or mechanisms support more than one plausible account.","aesthetic_strategy":"Present evidence plainly; let the reader compare its scope before attribution.","provenance":"author_declared"},
 {"id":"unease","emotion":"fear","role":"supporting","intended_effect":"Make the cost of a mistaken inference felt without presenting consensual care as sinister.","eliciting_condition":"A public discrepancy could be misread as someone's act, or one bounded answer could be mistaken for continuing consent.","aesthetic_strategy":"Keep pressure practical and interpersonal; do not manufacture a villain or standing duty.","provenance":"author_declared"},
 {"id":"recognition","emotion":"surprise","role":"supporting","intended_effect":"Give the reader satisfaction in seeing how local evidence fairly explains the discrepancy.","eliciting_condition":"An earlier visible clue connects to the precise scope of the final explanation.","aesthetic_strategy":"Make resolution follow from evidence already available and keep its claim proportionate.","provenance":"author_declared"}
]
complex_emotions = [
 {"id":"tender_recognition","title":"Tender recognition","basic_emotions":["surprise","joy"],"context":"The reader understands a fair local answer and sees neighbors respond with tenderness without converting a person's choice into a public claim."},
 {"id":"earned_trust","title":"Earned trust","basic_emotions":["joy","fear"],"context":"Confidence grows because neighbors respect the limits of evidence, permission, and future consent while leaving the ongoing Series open."}
]
genre_contracts = [{
 "genre_node_id":"mystery_genre","role":"governing","emotion_target_ids":["curiosity","unease","recognition"],"complex_emotion_ids":["tender_recognition","earned_trust"],
 "trope_functions":["A visible, fair clue lets the reader test what a local observation or mechanism establishes.","Public evidence communicates its scope without identifying the person whose action or reason is not established."],
 "trope_function_refs":[{"function_index":0,"trope_node_id":"fair_time_clue"},{"function_index":1,"trope_node_id":"bounded_public_record"}],
 "narrative_engine":"A distinct bounded discrepancy prompts a fair inquiry; visible evidence resolves the local question and preserves resident choice without making consensual care a villain.",
 "structural_pattern":"Establish a legible discrepancy, preserve plausible readings, compare evidence within permitted scope, reveal what it does and does not establish, then make only a proportionate response.",
 "aesthetic_strategies":["Make the relevant object, measurement, or version difference readable as a clue.","Keep identities and reasons private when they are not needed to solve the question.","Allow social tenderness alongside intellectual satisfaction."],
 "payoff_expectations":["Each Book resolves its central local mystery through evidence available to the reader.","The answer preserves resident choice and does not imply that an expired offer or one-time permission renews itself.","A proportionate response carries learning forward without closing the accepted ongoing Series."]
}]
candidate = {
 "schema_version":2,
 "summary":"Rooms in Common remains an ongoing Series of fair, bounded mysteries in one shared building. Books 1-6 established purpose-bound offers and open intervals. Books 7-11 then use distinct local engines: a rain-basin seep, a washer machine-cycle count, a theatre cue-version mismatch, a landing sensor blind zone, and a rooftop/courtyard airflow discrepancy. Across these cases, inspectable evidence resolves what the local clue establishes while resident identity, private reasons, and future consent remain outside public inference. Inez's evidence practice and her changing, freely chosen connection with Nessa can continue without creating a standing duty. Book 11, The Courtyard Compass, is the current selected Book; the Series remains open.",
 "nodes":nodes,"links":links,"phases":phases,
 "open_questions":["How can shared practices preserve affected residents' choices and keep private details out of public display?"],
 "open_question_ids":["q-series-practice-privacy"],"opportunities":[],"interpretations":[],
 "emotion_targets":emotions,"complex_emotions":complex_emotions,"genre_contracts":genre_contracts,"genre_interactions":[]
}
validated = ArchitectureCandidate.model_validate(candidate, context={"new_host_agent_response":True})
text = json.dumps(validated.model_dump(mode="json"),ensure_ascii=False,indent=2)
response = {
 "schema":RESPONSE_SCHEMA,"request_id":request["request_id"],"candidate_id":request["candidate_id"],"request_sha256":REQUEST_SHA,
 "text":text,"backend":"host-agent","runtime":"local-current-session","model":"GPT-6",
 "completed_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"elapsed_seconds":0.0
}
(COMMANDS/'book11-series-architecture-agent-response.json').write_text(json.dumps(response,ensure_ascii=False,indent=2),encoding='utf-8')
server=BeginnerWorkspaceServer(PROJECT,port=0)
server.start_in_thread()
try:
 req=Request(f'http://127.0.0.1:{server.port}/api/beginner/studio/canvases/{CANVAS}/architecture/host-agent-response',data=json.dumps(response).encode('utf-8'),headers={'Content-Type':'application/json'},method='POST')
 with urlopen(req,timeout=60) as result:
  body=json.loads(result.read())
  (COMMANDS/'book11-series-architecture-agent-completion.response.json').write_text(json.dumps(body,ensure_ascii=False,indent=2),encoding='utf-8')
  print(f"HTTP {result.status}; candidate_request={body.get('candidate_request_sha256')}; nodes={len(body.get('candidate',{}).get('nodes',[]))}; links={len(body.get('candidate',{}).get('links',[]))}; review={body.get('review',{}).get('status') if body.get('review') else None}")
finally:
 server.stop()
