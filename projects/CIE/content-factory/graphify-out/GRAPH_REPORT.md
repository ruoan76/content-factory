# Graph Report - .  (2026-05-05)

## Corpus Check
- 194 files · ~26,079,366 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 3745 nodes · 5126 edges · 221 communities detected
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 117 edges (avg confidence: 0.5)
- Token cost: 0 input · 0 output

## God Nodes (most connected - your core abstractions)
1. `HTTPError` - 107 edges
2. `SignalsV3Tests` - 41 edges
3. `ProgressDisplay` - 31 edges
4. `_compute()` - 23 edges
5. `compose()` - 22 edges
6. `build()` - 21 edges
7. `_connect()` - 20 edges
8. `PlannerV3Tests` - 19 edges
9. `qa_video()` - 17 edges
10. `Spinner` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Unit tests for dedupe.py: text normalization, similarity metrics, and deduplicat` --uses--> `SourceItem`  [INFERRED]
  skills/last30days/tests/test_dedupe_v3.py → skills/last30days/scripts/lib/schema.py
- `Tests for Truth Social source module.` --uses--> `HTTPError`  [INFERRED]
  skills/last30days/tests/test_truthsocial.py → skills/last30days/scripts/lib/http.py
- `Test HTML tag stripping.` --uses--> `HTTPError`  [INFERRED]
  skills/last30days/tests/test_truthsocial.py → skills/last30days/scripts/lib/http.py
- `Test query preprocessing.` --uses--> `HTTPError`  [INFERRED]
  skills/last30days/tests/test_truthsocial.py → skills/last30days/scripts/lib/http.py
- `Test date parsing from Mastodon status.` --uses--> `HTTPError`  [INFERRED]
  skills/last30days/tests/test_truthsocial.py → skills/last30days/scripts/lib/http.py

## Communities

### Community 0 - "Community 0"
Cohesion: 0.01
Nodes (196): get(), get_reddit_json(), HTTPError, log(), post(), post_raw(), HTTP utilities for last30days skill (stdlib only)., Make a POST request with JSON body. (+188 more)

### Community 1 - "Community 1"
Cohesion: 0.03
Nodes (35): _candidate(), _item(), Unit tests for untested internal functions across rerank, render, planner, and s, render._assess_data_freshness must not treat days_ago=0 as falsy., Rerank demotion must have a clean boundary at exactly 20.0., Slash regex must not misclassify compound terms as comparisons., Generic formatter must not garble output for unknown sources., Default depth must not aggressively limit sources for any intent.      E2E testi (+27 more)

### Community 2 - "Community 2"
Cohesion: 0.02
Nodes (87): Tests for watchlist.py command functions., Test removing an existing topic., Test removing a topic that doesn't exist., Test listing when no topics exist., Test listing with multiple topics., Test configuring delivery channel., Test configuring daily budget., Test that unknown config key raises error. (+79 more)

### Community 3 - "Community 3"
Cohesion: 0.03
Nodes (88): _check_file_permissions(), config_exists(), _decode_jwt_payload(), extract_browser_credentials(), extract_chatgpt_account_id(), _find_project_env(), get_codex_access_token(), get_config() (+80 more)

### Community 4 - "Community 4"
Cohesion: 0.04
Nodes (48): _make_plan(), _make_runtime(), _make_source_item(), PipelineV3Tests, _retrieve_stream should return empty when source is rate-limited., R1: Phase 2 entity drilling should be wired into the pipeline., _run_supplemental_searches must be a callable in pipeline module., X source fetch count must be capped by MAX_SOURCE_FETCHES. (+40 more)

### Community 5 - "Community 5"
Cohesion: 0.04
Nodes (40): Candidate, candidate_from_dict(), candidate_source_label(), candidate_sources(), Cluster, cluster_from_dict(), _drop_none(), _first_non_none() (+32 more)

### Community 6 - "Community 6"
Cohesion: 0.05
Nodes (66): _compute_relevance(), enrich_candidates_with_stars(), _enrich_external_repo(), _enrich_own_repo(), _enrich_project_repo(), _enrich_top_items(), extract_repo_refs(), _fetch_item_comments() (+58 more)

### Community 7 - "Community 7"
Cohesion: 0.04
Nodes (65): _extract_core_subject(), _log(), _parse_items(), parse_pinterest_response(), Pinterest search via ScrapeCreators API for /last30days.  Uses ScrapeCreators RE, Parse Pinterest search response to normalized format.      Returns:         List, Search Pinterest via ScrapeCreators API.      Args:         topic: Search topic, Extract core subject from verbose query for Pinterest search. (+57 more)

### Community 8 - "Community 8"
Cohesion: 0.05
Nodes (62): auto_detect_run_id(), batch_generate_skill(), build_image_prompt(), _comfy_req_kw(), generate_audio_segment(), infer_style_from_slide_visual_type(), load_reference_audio(), load_slides_json() (+54 more)

### Community 9 - "Community 9"
Cohesion: 0.05
Nodes (61): generate_daily(), generate_weekly(), main(), _parse_sqlite_utc_timestamp(), Generate weekly digest data with trend analysis., Load a saved briefing by date., Save briefing data to local archive., Generate daily briefing data.      Returns structured data for the agent to synt (+53 more)

### Community 10 - "Community 10"
Cohesion: 0.03
Nodes (28): _DummyProc, Tests for YouTube transcript highlights and yt-dlp safety flags., Tests for _fetch_transcript_direct() — direct HTTP transcript fetching., Return watch HTML or VTT depending on URL., Happy path: extracts VTT text from a page with captions., Video with no caption tracks returns None., HTTP timeout on watch page returns None., VTT from direct fetch produces clean plaintext via _clean_vtt(). (+20 more)

### Community 11 - "Community 11"
Cohesion: 0.07
Nodes (61): _aggregate_engagement(), _assess_data_freshness(), _assistant_safety_lines(), _comment_insight(), _compose_backend(), _compute_delivery_fields(), detect_run_dir(), _existing_output_fallback() (+53 more)

### Community 12 - "Community 12"
Cohesion: 0.03
Nodes (19): parse_hackernews_response must emit 'comments' (not 'num_comments')., engagement_raw for HN must weight both points and comments., X: likes at 0.55 should dominate over quotes at 0.05., Missing fields default to 0, no crash., YouTube: views at 0.50 should dominate over comments at 0.15., Bluesky: likes at 0.40 should dominate over quotes at 0.10., Truth Social: likes at 0.45 should dominate over replies at 0.25., Engagement must have enough weight to differentiate otherwise-equal items. (+11 more)

### Community 13 - "Community 13"
Cohesion: 0.04
Nodes (30): Tests for the first-run setup wizard module., Tests for yt-dlp auto-install via Homebrew in run_auto_setup()., Tests for write_setup_config()., Creates .env file with SETUP_COMPLETE and FROM_BROWSER., Tests for is_first_run()., Appends to existing .env without overwriting keys., If SETUP_COMPLETE or FROM_BROWSER already exist, don't duplicate., SETUP_COMPLETE not in config -> first run. (+22 more)

### Community 14 - "Community 14"
Cohesion: 0.06
Nodes (19): _build_nux_message(), Colors, _completion_sources(), _format_completion_part(), print_phase(), ProgressDisplay, Terminal UI utilities for last30days skill., Build conversational NUX message with dynamic source status. (+11 more)

### Community 15 - "Community 15"
Cohesion: 0.04
Nodes (14): Verify enrich_with_comments picks threads by total engagement, not list order., A thread with 1387 comments but score:1 should be enriched before         a thre, With a budget of 1, only the highest-engagement thread gets enriched., Tests for the enrichment time budget in enrich_with_comments()., When enrichment is fast, all items get comments., With budget=0, items are returned without enrichment (not discarded)., If enrichment raises, items are returned without comments., TestEnrichmentBudget (+6 more)

### Community 16 - "Community 16"
Cohesion: 0.04
Nodes (17): Tests for OpenClaw setup and device auth functions., Tests for run_device_auth()., Tests for poll_device_auth()., Tests for run_openclaw_setup()., Tests for fetch_api_key()., Tests for run_full_device_auth()., Tests for auth_with_pat()., Tests for clipboard-first behavior in run_full_device_auth(). (+9 more)

### Community 17 - "Community 17"
Cohesion: 0.07
Nodes (44): _candidate_text(), cluster_candidates(), _cluster_uncertainty(), _entity_overlap(), _extract_entities(), _merge_entity_clusters(), _mmr_representatives(), Candidate clustering and representative selection. (+36 more)

### Community 18 - "Community 18"
Cohesion: 0.07
Nodes (46): _compute_post_relevance(), _dedupe_posts(), discover_subreddits(), enrich_with_comments(), expand_reddit_queries(), _extract_core_subject(), _extract_date(), _extract_score() (+38 more)

### Community 19 - "Community 19"
Cohesion: 0.05
Nodes (23): _create_chrome_cookies_db(), _encrypt_value_v10(), _encrypt_value_v10_with_sha_prefix(), Tests for Chrome cookie extraction on macOS., Encrypt then decrypt — verifies the full pipeline works., Chrome 130+ (db_version >= 24) strips 32-byte SHA-256 prefix., Wrong key should either fail decryption or produce garbage., v10 prefix with no ciphertext should return None. (+15 more)

### Community 20 - "Community 20"
Cohesion: 0.07
Nodes (39): _make_reddit_listing(), _mock_urlopen_ok(), Tests for scripts/lib/reddit_public.py — standalone Reddit public JSON search., Subreddit-scoped search works., 429 response triggers retries, eventually returns partial results., HTML response (anti-bot) is detected, returns empty., Network timeout returns empty., Build a Reddit listing JSON structure from a list of post dicts. (+31 more)

### Community 21 - "Community 21"
Cohesion: 0.07
Nodes (24): _base_config(), _base_results(), _compute(), Tests for post-research quality score and upgrade nudge.  Reddit is always a cor, +X + yt-dlp -> 100%. No SC needed for full core coverage., Full core coverage with zero paid keys., +X + yt-dlp + SC -> still 100%, SC adds bonus sources., SC key should not change core score - it only adds bonus sources. (+16 more)

### Community 22 - "Community 22"
Cohesion: 0.08
Nodes (43): _clean_vtt(), enrich_with_comments(), expand_youtube_queries(), _extract_core_subject(), extract_transcript_highlights(), fetch_transcript(), _fetch_transcript_direct(), _fetch_transcript_ytdlp() (+35 more)

### Community 23 - "Community 23"
Cohesion: 0.05
Nodes (12): Tests for reddit.py — ScrapeCreators Reddit search module., Tests for _parse_date()., Tests for _extract_core_subject()., Tests for DEPTH_CONFIG structure., Tests for expand_reddit_queries()., Tests for discover_subreddits()., TestDepthConfig, TestDiscoverSubreddits (+4 more)

### Community 24 - "Community 24"
Cohesion: 0.05
Nodes (16): Adversarial query tests for the v3 planner.  These target edge cases found durin, React/Vue/Svelte' should be detected as comparison intent     and produce entity, Entities that are also common English words (Swift, Rust, Go)     must survive e, difference between X and Y' should extract both entities., and' must not split entities outside 'difference between' context., Trailing preposition phrases must not leak into entity strings., TestAndFalsePositive, TestDegenerateInputs (+8 more)

### Community 25 - "Community 25"
Cohesion: 0.05
Nodes (39): Tests for store.py - SQLite research accumulator and watchlist storage., Test that findings_from_report extracts items from all sources in items_by_sourc, Test that HN items are extracted correctly (PR #85 feature)., Test that Polymarket items are extracted correctly (PR #85 feature)., Test that limit parameter works correctly., Test that empty sources in items_by_source don't cause issues., Create a temporary database for testing., Test that missing optional fields (author, snippet) are handled gracefully. (+31 more)

### Community 26 - "Community 26"
Cohesion: 0.08
Nodes (28): build_judge_prompt(), build_parser(), build_ranked_items(), call_gemini_judge(), create_eval_env(), create_worktree(), extract_gemini_text(), get_judgments() (+20 more)

### Community 27 - "Community 27"
Cohesion: 0.08
Nodes (25): extract_gemini_text(), extract_json(), extract_openai_text(), GeminiClient, mock_runtime(), normalize_openai_compat_chat_completions_url(), OpenAIClient, OpenAICompatibleClient (+17 more)

### Community 28 - "Community 28"
Cohesion: 0.11
Nodes (39): build_subtitles_vf_filter(), build_verbatim_captions(), build_zoompan_expr(), compose(), compute_input_hash(), _data_report_chart_paths_by_slide_id(), _deep_merge_profiles(), detect_audio_provenance() (+31 more)

### Community 29 - "Community 29"
Cohesion: 0.05
Nodes (6): TestDepthConfig, TestExpandXquikQueries, TestParseTweet, TestParseXquikResponse, TestSafeInt, TestSearchXquik

### Community 30 - "Community 30"
Cohesion: 0.05
Nodes (6): ProvidersV3Tests, TestExtractGeminiText, TestExtractJson, TestExtractOpenAIText, TestParseCodexStream, TestParseSSEChunk

### Community 31 - "Community 31"
Cohesion: 0.05
Nodes (13): Tests for query.py — shared query utilities., Verify NOISE_WORDS superset covers all platform sets., Tests for extract_core_subject() with default noise set., Tests for extract_compound_terms()., Tests for max_words parameter., Tests for strip_suffixes parameter., Tests for noise override parameter., TestCustomNoise (+5 more)

### Community 32 - "Community 32"
Cohesion: 0.08
Nodes (19): Tests for the top-3 comments rendering in compact cluster view., Helper: build a report with a single candidate carrying given comments., Reddit candidate with 5 comments (scores 500, 200, 50, 8, 3) renders 3., Reddit candidate with 1 comment renders 1., Reddit candidate with 0 comments renders no comment section., Non-Reddit candidate doesn't render comments when metadata has none., All comments below score 10 renders no comment section., Tests for Best Takes section in compact output and fun tags on candidates. (+11 more)

### Community 33 - "Community 33"
Cohesion: 0.13
Nodes (34): check_speaker_script_format(), check_startup_card(), check_subtitle_alignment_artifacts(), gate(), is_sample_run(), load_content_integrity_map(), _load_defaults_yaml(), load_json() (+26 more)

### Community 34 - "Community 34"
Cohesion: 0.09
Nodes (15): FusionV3Tests, make_item(), make_item_with_author(), Sources with best local_relevance < 0.25 do not get reserved slots.          Cre, When all sources are below the relevance threshold, no reserved slots         ar, Source with best local_relevance exactly at the threshold (0.25)         qualifi, Per-author cap: no single author should have more than 3 items in fused pool., @grok scenario: 8 items from the same author, only best 3 survive. (+7 more)

### Community 35 - "Community 35"
Cohesion: 0.07
Nodes (6): _ok_completed(), test_content_flow_warn_mode_for_demo_runs(), test_d_and_e_no_longer_use_markdown_content_integrity(), test_d_gate_can_fail_on_warnings_from_run_yaml(), test_f_gate_blocks_when_publishable_false_and_policy_enabled(), test_f_gate_warns_when_publishable_false_and_policy_disabled()

### Community 36 - "Community 36"
Cohesion: 0.09
Nodes (32): check_npm_available(), _extract_core_subject(), _first_of(), get_bird_status(), _has_injected_credentials(), _has_process_credentials(), install_bird(), is_bird_authenticated() (+24 more)

### Community 37 - "Community 37"
Cohesion: 0.14
Nodes (30): _actual_renderer(), _audio_gate_settings(), _audio_source_gate_settings(), _check_audio_padding_issues(), _check_audio_source_and_freshness(), _check_one_video_file(), _data_report_manifest_chart_slide_ids(), evaluate_visual_consistency() (+22 more)

### Community 38 - "Community 38"
Cohesion: 0.08
Nodes (19): mock_firefox_env(), Tests for browser cookie extraction module., When multiple profiles exist, the one with Default=1 is used., Returns None when Firefox profiles directory doesn't exist., Returns None when cookies.sqlite has no rows., Returns None when cookies exist but not for the target domain., Falls back to first profile on disk when profiles.ini is garbage., Create a mock Firefox profiles directory with cookies.sqlite.      Returns (prof (+11 more)

### Community 39 - "Community 39"
Cohesion: 0.08
Nodes (14): _build_binary_cookies_file(), _build_cookie_record(), _build_page(), Tests for Safari binary cookie extraction., Domain '.x.com' in cookie should match search for 'x.com'., Build a single binary cookie record., Random bytes after valid magic should not crash., Build a binary cookies page from a list of cookie records. (+6 more)

### Community 40 - "Community 40"
Cohesion: 0.1
Nodes (29): extract_chrome_cookies(), extract_cookies(), extract_cookies_with_source(), extract_firefox_cookies(), _extract_firefox_with_source(), extract_safari_cookies(), _fallback_find_profile(), _find_default_profile() (+21 more)

### Community 41 - "Community 41"
Cohesion: 0.07
Nodes (5): Tests for entity_extract module., TestExtractEntities, TestExtractSubreddits, TestExtractXHandles, TestExtractXHashtags

### Community 42 - "Community 42"
Cohesion: 0.07
Nodes (7): Tests for relevance.py — shared relevance scoring.  Migrated from test_youtube_r, Tests for hashtag-aware relevance (TikTok/Instagram pattern)., Tests for tokenize()., Tests for token_overlap_relevance()., TestHashtagRelevance, TestTokenize, TestTokenOverlapRelevance

### Community 43 - "Community 43"
Cohesion: 0.12
Nodes (28): _clean_webvtt(), expand_tiktok_queries(), _extract_core_subject(), fetch_captions(), _hashtag_search(), _infer_query_intent(), _log(), _parse_date() (+20 more)

### Community 44 - "Community 44"
Cohesion: 0.15
Nodes (27): _apply_camera_policy(), build(), _camera_name(), _compute_layout_plan(), _compute_visual_quality_report(), _data_report_chart_sources(), _extract_numeric_tokens(), _extract_scene_beats() (+19 more)

### Community 45 - "Community 45"
Cohesion: 0.07
Nodes (5): TestAutoResolve, TestBuildContextSummary, TestExtractSubreddits, TestExtractXHandle, TestHasBackend

### Community 46 - "Community 46"
Cohesion: 0.11
Nodes (10): build_parser(), emit_output(), main(), _missing_sources_for_promo(), parse_search_flag(), persist_report(), save_output(), _show_runtime_ui() (+2 more)

### Community 47 - "Community 47"
Cohesion: 0.08
Nodes (10): _load_fixture(), Tests for reddit_enrich.py — comment enrichment and parsing., Tests for extract_comment_insights()., Tests for extract_reddit_path()., Tests for parse_thread_data() using fixture., Tests for get_top_comments()., TestExtractCommentInsights, TestExtractRedditPath (+2 more)

### Community 48 - "Community 48"
Cohesion: 0.12
Nodes (13): ClusterV3Tests, make_candidate(), Different topics should stay separate even with some entity overlap (e.g., 'Kany, Two single-source clusters from the same source should not merge via entity pass, Polymarket clusters must not merge with non-Polymarket clusters via entity overl, A Polymarket prediction about Sam Altman should not merge into a news cluster ab, Two Polymarket items about the same topic are not blocked by the Polymarket guar, Non-Polymarket clusters with entity overlap should still merge (existing behavio (+5 more)

### Community 49 - "Community 49"
Cohesion: 0.13
Nodes (26): expand_instagram_queries(), _extract_core_subject(), _extract_hashtags(), fetch_captions(), _infer_query_intent(), _log(), _parse_date(), parse_instagram_response() (+18 more)

### Community 50 - "Community 50"
Cohesion: 0.08
Nodes (7): Tests for dates module., TestDaysAgo, TestGetDateConfidence, TestGetDateRange, TestParseDate, TestRecencyScore, TestTimestampToDate

### Community 51 - "Community 51"
Cohesion: 0.08
Nodes (7): PlannerV3Tests, how_to routing should include additional sources beyond the core ones., TikTok and Instagram are no longer excluded from prediction intent., TikTok and Instagram are no longer excluded from opinion intent., Polymarket should not be excluded from comparison intent plans., Polymarket should remain excluded from how_to and concept intents., Polymarket should not be excluded from opinion intent plans.

### Community 52 - "Community 52"
Cohesion: 0.1
Nodes (23): auth_with_pat(), fetch_api_key(), get_setup_status_text(), is_first_run(), poll_device_auth(), First-run setup wizard for last30days.  Detects first run, performs auto-setup (, Write SETUP_COMPLETE and FROM_BROWSER to the .env file.      Creates the file an, Return a human-readable summary of auto-setup results.      Args:         result (+15 more)

### Community 53 - "Community 53"
Cohesion: 0.09
Nodes (6): Tests for GitHub source module., TestComputeRelevance, TestParseDate, TestParseRepoFromUrl, TestResolveToken, TestSearchGithub

### Community 54 - "Community 54"
Cohesion: 0.09
Nodes (3): Tests for YouTube relevance scoring., TestComputeRelevance, TestTokenize

### Community 55 - "Community 55"
Cohesion: 0.18
Nodes (21): _build_prompt(), _chat_complete(), generate_speaker_script_from_article(), _load_slides_meta(), _load_yaml(), main(), _merge_speaker_config(), _normalize_project_keywords() (+13 more)

### Community 56 - "Community 56"
Cohesion: 0.22
Nodes (21): _build_prompt(), _comparison_entities(), _default_cluster_mode(), _default_freshness(), _default_source_weights(), _default_sources_for_intent(), _fallback_plan(), _how_to_sources() (+13 more)

### Community 57 - "Community 57"
Cohesion: 0.19
Nodes (21): _date_confidence(), _domain_from_url(), filter_by_date_range(), _normalize_github(), _normalize_grounding(), _normalize_hackernews(), _normalize_microblog(), _normalize_pinterest() (+13 more)

### Community 58 - "Community 58"
Cohesion: 0.1
Nodes (7): Tests for instagram.py — ScrapeCreators Instagram search module., Tests for tokenize() from relevance module., Tests for _compute_relevance()., Tests for DEPTH_CONFIG., TestComputeRelevance, TestInstagramDepthConfig, TestTokenize

### Community 59 - "Community 59"
Cohesion: 0.14
Nodes (20): _compute_relevance(), _enrich_post(), _enrich_posts(), _fetch_json(), _log(), _parse_posts(), Standalone Reddit public JSON search module.  Searches Reddit using the free pub, Parse Reddit listing JSON into normalized post dicts. (+12 more)

### Community 60 - "Community 60"
Cohesion: 0.1
Nodes (4): BraveSearchTests, ExaSearchTests, SerperSearchTests, WebSearchDispatchTests

### Community 61 - "Community 61"
Cohesion: 0.19
Nodes (15): collectTextFields(), collectTweetResultsFromEntry(), extractArticleMetadata(), extractArticleText(), extractMedia(), extractNoteTweetText(), extractTweetText(), firstText() (+7 more)

### Community 62 - "Community 62"
Cohesion: 0.21
Nodes (18): _apply_fallback_scores(), _apply_fun_fallback(), _apply_fun_scores(), _apply_llm_scores(), _apply_single_fun_fallback(), _build_fun_prompt(), _build_prompt(), _extract_comment_text() (+10 more)

### Community 63 - "Community 63"
Cohesion: 0.15
Nodes (18): expand_xquik_queries(), _extract_core_subject(), _log(), _parse_tweet(), parse_xquik_response(), Xquik X search source for the v3.0.0 last30days pipeline.  Uses the Xquik REST A, Search X via Xquik and return results.      Xquik API returns full engagement da, Extract items from search response.      Args:         response: Response dict f (+10 more)

### Community 64 - "Community 64"
Cohesion: 0.15
Nodes (18): Exception, enrich_reddit_item(), enrich_reddit_item_sc(), extract_comment_insights(), extract_reddit_path(), fetch_thread_data(), get_top_comments(), parse_thread_data() (+10 more)

### Community 65 - "Community 65"
Cohesion: 0.22
Nodes (5): FakeProvider, make_candidate(), make_plan(), Items with engagement score higher than those without., RerankV3Tests

### Community 66 - "Community 66"
Cohesion: 0.15
Nodes (11): _make_candidate(), Tests for the fun judge heuristic fallback in rerank.py., Verify _extract_comment_text handles edge cases., Build a minimal Candidate with optional source_items carrying top_comments., Heuristic fallback reads comment text, not just title+snippet., A candidate with 'lmao' in a top_comment should get the marker bonus., A candidate with a short punchy comment should score higher shortness         bo, A candidate with no source_items/comments still scores based on title+snippet. (+3 more)

### Community 67 - "Community 67"
Cohesion: 0.2
Nodes (17): annotate_stream(), engagement_raw(), freshness(), _generic_engagement(), local_relevance(), log1p_safe(), normalize(), _passes_engagement_floor() (+9 more)

### Community 68 - "Community 68"
Cohesion: 0.22
Nodes (16): analyze(), augment_data_report_speaker_metrics(), _data_report_manifest_chart_row_count(), _extract_body(), _has_action(), _has_colloquial(), _has_data_report_numeric_signal(), _has_evidence() (+8 more)

### Community 69 - "Community 69"
Cohesion: 0.18
Nodes (16): check_data_explanation(), check_emotional_content(), check_golden_sentences(), check_memory_points(), check_storytelling(), check_voiceover_quality(), load_storyboard(), main() (+8 more)

### Community 70 - "Community 70"
Cohesion: 0.17
Nodes (16): auto_resolve(), _build_context_summary(), _extract_github_repos(), _extract_github_user(), _extract_subreddits(), _extract_x_handle(), _has_backend(), _log() (+8 more)

### Community 71 - "Community 71"
Cohesion: 0.23
Nodes (15): check_run_audio(), collect_segments(), concat_to_audio_full(), _ffprobe_duration(), link_mlx_slides(), main(), pad_segments_to_storyboard_slots(), Write segment_NN_000.wav (stereo s16le silence) per scene duration. (+7 more)

### Community 72 - "Community 72"
Cohesion: 0.16
Nodes (4): Tests for expand_tiktok_queries() multi-query generation., TestExpandTikTokQueries, TestTikTokAuthorTypeSafety, TestTikTokStatsZeroPreserved

### Community 73 - "Community 73"
Cohesion: 0.28
Nodes (15): buildEmpty(), cookieHeader(), envFlagEnabled(), extractCookiesFromBrowser(), extractCookiesFromChrome(), extractCookiesFromFirefox(), extractCookiesFromSafari(), labelForSource() (+7 more)

### Community 74 - "Community 74"
Cohesion: 0.18
Nodes (1): TwitterClientBase

### Community 75 - "Community 75"
Cohesion: 0.18
Nodes (13): analyze_expression_diversity(), classify_opening(), _normalize_sig(), _opening_snippet(), E-QC-01: voiceover opening-pattern diversity (improvement point 9).  Writes qc/e, Coarse bucket for diversity stats (first match wins)., Returns report dict with keys:       pattern_distribution, opening_signature_cou, load_extra_repeated_phrases() (+5 more)

### Community 76 - "Community 76"
Cohesion: 0.26
Nodes (13): dedupe_items(), get_ngrams(), hybrid_similarity(), item_text(), jaccard_similarity(), normalize_text(), prepared_similarity(), _PreparedText (+5 more)

### Community 77 - "Community 77"
Cohesion: 0.23
Nodes (13): build_pptx_with_images(), find_image_for_slide(), find_images_dir(), main(), _move_shape_to_back(), Send a shape to the back of slide z-order., Find images directory with fallbacks, Find image file for slide number with multiple naming patterns (+5 more)

### Community 78 - "Community 78"
Cohesion: 0.15
Nodes (13): days_ago(), get_date_confidence(), get_date_range(), parse_date(), Date utilities for last30days skill., Calculate recency score (0-100).      0 days ago = 100, max_days ago = 0, clampe, Parse a date string in various formats.      Supports: YYYY-MM-DD, ISO 8601, Uni, Convert Unix timestamp to YYYY-MM-DD string. (+5 more)

### Community 79 - "Community 79"
Cohesion: 0.19
Nodes (12): _create_session(), _extract_core_subject(), _log(), parse_bluesky_response(), _parse_date(), Bluesky search via AT Protocol (requires app password).  Uses bsky.social for au, Parse date from Bluesky post to YYYY-MM-DD.      AT Protocol uses ISO 8601 forma, Search Bluesky via AT Protocol API.      Args:         topic: Search topic (+4 more)

### Community 80 - "Community 80"
Cohesion: 0.34
Nodes (13): brave_search(), _domain(), exa_search(), _in_date_range(), _normalize_date(), parallel_search(), _parse_serper_date(), Web search retrieval via Brave Search, Exa, and Serper. (+5 more)

### Community 81 - "Community 81"
Cohesion: 0.2
Nodes (13): _decrypt_v10_value(), _derive_aes_key(), extract_chrome_cookies_macos(), _get_chrome_encryption_key(), _get_db_version(), Chrome cookie extraction for macOS.  Extracts cookies from Chrome's encrypted SQ, Remove PKCS7 padding from decrypted data.      The last byte indicates the numbe, Get Chrome cookie database version from the meta table.      Returns 0 if meta t (+5 more)

### Community 82 - "Community 82"
Cohesion: 0.35
Nodes (12): applyFeatureOverrides(), getFeatureOverridesSnapshot(), loadFeatureOverrides(), mergeOverrides(), normalizeFeatureMap(), normalizeOverrides(), readOverridesFromEnv(), readOverridesFromFile() (+4 more)

### Community 83 - "Community 83"
Cohesion: 0.2
Nodes (7): buildArticleFeatures(), buildBookmarksFeatures(), buildHomeTimelineFeatures(), buildLikesFeatures(), buildSearchFeatures(), buildTimelineFeatures(), buildTweetDetailFeatures()

### Community 84 - "Community 84"
Cohesion: 0.28
Nodes (12): enforce_json_prompt(), extract_first_json_object(), http_post_json(), load_last30days_openai_text_extractor(), main(), make_funj_prompt(), make_planner_prompt(), make_rerank_prompt() (+4 more)

### Community 85 - "Community 85"
Cohesion: 0.21
Nodes (12): _extract_core_subject(), _log(), _parse_date(), parse_truthsocial_response(), Truth Social search via Mastodon-compatible API (requires bearer token).  Uses t, Parse Mastodon API response into normalized item dicts.      Returns:         Li, Strip HTML tags from Truth Social post content., Extract core subject from verbose query for Truth Social search. (+4 more)

### Community 86 - "Community 86"
Cohesion: 0.35
Nodes (10): auto_detect_run_id(), auto_match_images(), create_ppt(), find_images_by_pattern(), find_images_dir(), generate_output_path(), load_brand_config(), main() (+2 more)

### Community 87 - "Community 87"
Cohesion: 0.24
Nodes (3): Tests for expand_instagram_queries() multi-query generation., TestExpandInstagramQueries, TestInstagramOwnerTypeSafety

### Community 88 - "Community 88"
Cohesion: 0.23
Nodes (11): extract_safari_cookies_macos(), _parse_binary_cookies(), _parse_cookie_record(), _parse_page(), Safari binary cookie extractor for macOS.  Parses ~/Library/Cookies/Cookies.bina, Parse raw binary cookie data. Separated for testability., Read a null-terminated string from data starting at offset., Parse a single cookie record. Returns dict with url, name, value, path or None. (+3 more)

### Community 89 - "Community 89"
Cohesion: 0.23
Nodes (11): _build_note_url(), Xiaohongshu HTTP API search client for last30days.  Uses xpzouying/xiaohongshu-m, Convert Xiaohongshu count strings to int.      Supports plain ints and Chinese s, Convert millisecond timestamp to YYYY-MM-DD., Heuristic relevance score from engagement metrics., Build a stable Xiaohongshu note URL., Search Xiaohongshu feeds and normalize to web-item shape., _relevance_from_interactions() (+3 more)

### Community 90 - "Community 90"
Cohesion: 0.18
Nodes (3): likeCount=0 should not fall through to like_count=10., TestBirdXEngagementZero, TestVendoredBirdRuntime

### Community 91 - "Community 91"
Cohesion: 0.38
Nodes (9): analyze_script_emotion(), check_camera_emotion_match(), check_script_independence(), check_three_layer_logic(), generate_report(), load_script(), load_slides(), load_storyboard() (+1 more)

### Community 92 - "Community 92"
Cohesion: 0.38
Nodes (9): _find_cjk_font(), _load_json(), main(), _manifest_chart_paths(), Greedy line wrap (works for CJK without spaces)., render_one_slide(), _slides_by_id(), _text_width() (+1 more)

### Community 93 - "Community 93"
Cohesion: 0.33
Nodes (9): build_pptx(), _east_asian_ui_font(), main(), Prefer a CJK-capable UI font so 中文 renders reliably in .pptx., Headless export using LibreOffice if `soffice` is on PATH., _rel_to_repo(), _sha256_file(), _sha256_text() (+1 more)

### Community 94 - "Community 94"
Cohesion: 0.31
Nodes (9): _ensure_data_report_manifest(), ensure_layout(), _ensure_run_async_comms(), _ensure_run_yaml(), main(), When ``seed`` is true and manifest is absent, write a minimal asset_manifest + c, Create run-level overrides so key video behavior is explicit per run., Create run-level async communications file if missing. (+1 more)

### Community 95 - "Community 95"
Cohesion: 0.31
Nodes (9): create_qwen_workflow(), download_first_output_image(), get_history(), main(), queue_prompt(), 等待生成完成（返回 history 条目或 None）, 从 history 的 outputs 里取第一张图，经 /view 写入 output_path。, Qwen-Image：UNETLoader + CLIPLoader(type=qwen_image) + VAELoader（与官方模板一致） (+1 more)

### Community 96 - "Community 96"
Cohesion: 0.36
Nodes (8): cmd_batch(), cmd_one(), _generate_to_numpy(), _parse_srt(), 按句切分后再合并过短片段，降低单次 ICL 生成过早结束的概率。, _split_text_for_icl(), _synthesize_paragraph(), _write_wav_mono()

### Community 97 - "Community 97"
Cohesion: 0.27
Nodes (9): extract_entities(), _extract_subreddits(), _extract_x_handles(), _extract_x_hashtags(), Entity extraction from initial search results for supplemental searches., Extract key entities from Phase 1 results for supplemental searches.      Parses, Extract and rank @handles from X results.      Sources handles from:     1. auth, Extract and rank #hashtags from X results.      Returns hashtags ranked by frequ (+1 more)

### Community 98 - "Community 98"
Cohesion: 0.27
Nodes (9): _build_nudge_text(), compute_quality_score(), _is_x_active(), _is_youtube_active(), Post-research quality score and upgrade nudge.  Computes a quality score based o, Build human-readable nudge text describing what was missed.      Prioritizes fre, Check if X source is active (has credentials AND didn't error)., Check if YouTube source is active (yt-dlp installed). (+1 more)

### Community 99 - "Community 99"
Cohesion: 0.27
Nodes (9): _log(), _log_error(), parse_x_response(), xAI API client for X (Twitter) discovery., Extract text from string or localized object., Parse xAI response to extract X items.      Args:         response: Raw API resp, Search X for relevant posts using xAI API with live search.      Args:         a, _safe_text() (+1 more)

### Community 100 - "Community 100"
Cohesion: 0.27
Nodes (6): createRuntimeQueryIdStore(), discoverBundles(), fetchText(), parseSnapshot(), readSnapshotFromDisk(), resolveDefaultCachePath()

### Community 101 - "Community 101"
Cohesion: 0.39
Nodes (8): auto_detect_run_id(), concat_audio(), find_audio_dir(), find_ppt_file(), get_audio_duration(), main(), Skill 调用接口          Returns:         {             "success": bool,, sync_video_skill()

### Community 102 - "Community 102"
Cohesion: 0.22
Nodes (8): build_enhanced_typography_prompt(), create_optimized_workflow_config(), generate_text_overlay_with_pil(), optimize_comfyui_workflow_for_text(), 优化 ComfyUI 工作流以提高文字质量          Args:         workflow: ComfyUI 工作流字典         con, 使用 PIL 在底图上添加文字（最可靠的文字方案）          Args:         base_image_path: 底图路径         t, 创建优化的工作流配置          Args:         run_dir: run 目录         output_dir: 输出目录（默认 ru, 构建增强文字提示词          Args:         slide_brief: 幻灯片简述         key_text_elements: 关

### Community 103 - "Community 103"
Cohesion: 0.33
Nodes (8): check_cinematography_quality(), generate_report(), load_asset_manifest(), load_storyboard(), main(), Generate cinematography quality report., Load storyboard with cinematography info., Check if generated images actually reflect cinematography.          Checks:

### Community 104 - "Community 104"
Cohesion: 0.39
Nodes (8): align_one(), atempo_chain(), Cue, ffprobe_duration_seconds(), main(), parse_srt(), ffmpeg atempo supports [0.5, 2.0]. For factors outside, chain multiple     atem, _to_seconds()

### Community 105 - "Community 105"
Cohesion: 0.53
Nodes (8): build_parser(), main(), run_command(), verify_diagnose(), verify_eval(), verify_latency(), verify_smoke(), verify_unit()

### Community 106 - "Community 106"
Cohesion: 0.46
Nodes (7): load_json(), 执行回归测试          Args:         benchmark_run: 基准 run ID，默认使用 model-first-sample, run_regression(), sha256_file(), validate_durations(), validate_hashes(), validate_schema_compliance()

### Community 107 - "Community 107"
Cohesion: 0.61
Nodes (7): _load_json(), main(), regenerate_captions(), _save_json(), _slide_ref_to_num(), sync_slides_speaker_notes(), sync_storyboard_voiceovers()

### Community 108 - "Community 108"
Cohesion: 0.43
Nodes (6): _load_json(), main(), run_acceptance(), _run_cmd(), _run_validate_all(), _summarize_run()

### Community 109 - "Community 109"
Cohesion: 0.54
Nodes (7): check_narration_foundation(), _is_sample_run(), _load_run_cfg(), main(), _norm_text(), _parse_srt_cue_count(), _slide_ref_to_num()

### Community 110 - "Community 110"
Cohesion: 0.43
Nodes (7): get_profile(), load_json(), main(), qa_deck(), Non-blocking hints when run is explicitly forked to data-report interpretation., save_json(), _warn_data_report_interpretation_profile()

### Community 111 - "Community 111"
Cohesion: 0.36
Nodes (2): make_item(), SnippetV3Tests

### Community 112 - "Community 112"
Cohesion: 0.25
Nodes (1): DatesV3Tests

### Community 113 - "Community 113"
Cohesion: 0.25
Nodes (1): TestExtractSubreddits

### Community 114 - "Community 114"
Cohesion: 0.25
Nodes (1): RelevanceCoreV3Tests

### Community 115 - "Community 115"
Cohesion: 0.54
Nodes (2): RegressionTests, run_mock_json()

### Community 116 - "Community 116"
Cohesion: 0.57
Nodes (6): check_schema_like(), get_profile(), load_json(), main(), qa_storyboard(), save_json()

### Community 117 - "Community 117"
Cohesion: 0.29
Nodes (1): EnvV3Tests

### Community 118 - "Community 118"
Cohesion: 0.43
Nodes (3): Wrap items list in the xAI response envelope., TestXaiXEngagementZero, _wrap_items()

### Community 119 - "Community 119"
Cohesion: 0.29
Nodes (1): QueryV3Tests

### Community 120 - "Community 120"
Cohesion: 0.6
Nodes (5): _extract_mean_volume_db(), _load_yaml(), main(), _resolve_run_dir(), _resolve_threshold()

### Community 121 - "Community 121"
Cohesion: 0.6
Nodes (5): _load_json(), main(), _probe_video(), _save_json(), sync()

### Community 122 - "Community 122"
Cohesion: 0.47
Nodes (5): load_run_data(), main(), Update run index with new run data., Extract key information from a completed run., update_index()

### Community 123 - "Community 123"
Cohesion: 0.53
Nodes (5): check_manifest(), load_json(), main(), Validate runs/<id>/assets/data_report/asset_manifest.json for data-report interp, Return (blocking_issues, warnings).

### Community 124 - "Community 124"
Cohesion: 0.53
Nodes (5): _looks_like_json(), _looks_like_srt_header(), main(), Heuristic: first non-empty lines resemble SRT index + arrow timeline., scan_file()

### Community 125 - "Community 125"
Cohesion: 0.33
Nodes (1): UiV3Tests

### Community 126 - "Community 126"
Cohesion: 0.33
Nodes (5): debug(), Shared logging utilities for last30days skill., Log debug message to stderr (only when LAST30DAYS_DEBUG is set)., Log a source module message to stderr.      Args:         prefix: Source label (, source_log()

### Community 127 - "Community 127"
Cohesion: 0.47
Nodes (5): _domain(), _log(), Perplexity Sonar Pro / Deep Research via OpenRouter API.  Queries Perplexity mod, Search via Perplexity Sonar Pro or Deep Research through OpenRouter.      Args:, search()

### Community 128 - "Community 128"
Cohesion: 0.47
Nodes (5): extract_best_snippet(), Best-window extraction for rerankable evidence snippets., Prefer existing snippets, else extract the best matching evidence window., _truncate_words(), _windows()

### Community 129 - "Community 129"
Cohesion: 0.7
Nodes (4): collect_segments(), ffprobe_duration(), main(), sync_storyboard()

### Community 130 - "Community 130"
Cohesion: 0.7
Nodes (4): analyze(), load_profiles(), main(), _merge_profile()

### Community 131 - "Community 131"
Cohesion: 0.7
Nodes (4): _f_video_artifact(), _load_json(), main(), verify()

### Community 132 - "Community 132"
Cohesion: 0.7
Nodes (4): main(), parse_startup_card(), validate_gate_logic(), validate_startup_card()

### Community 133 - "Community 133"
Cohesion: 0.6
Nodes (4): _color_for_slide(), main(), Deterministic blue-grey ramp (enterprise-ish)., _sha256_file()

### Community 134 - "Community 134"
Cohesion: 0.5
Nodes (4): check_strict_both_mobile_assets(), _load_json(), Strict + output_mode=both: mobile-tagged assets must cover every storyboard scen, Returns (blocking_issues, warnings, failed_video_profiles).      failed_video_pr

### Community 135 - "Community 135"
Cohesion: 0.7
Nodes (4): create_video_from_images_and_audio(), generate_audio_segments(), main(), parse_speaker_script()

### Community 136 - "Community 136"
Cohesion: 0.4
Nodes (2): 429 retries must be capped at max_429_retries to avoid wasting latency., Test429RetryLimit

### Community 137 - "Community 137"
Cohesion: 0.4
Nodes (1): NormalizeV3Tests

### Community 138 - "Community 138"
Cohesion: 0.5
Nodes (3): main(), Run a query and return parsed JSON + timing., run_query()

### Community 139 - "Community 139"
Cohesion: 0.83
Nodes (3): check_research(), load_json(), main()

### Community 140 - "Community 140"
Cohesion: 0.83
Nodes (3): load_yaml(), merge_dict(), resolve_asset_provider_settings()

### Community 141 - "Community 141"
Cohesion: 0.83
Nodes (3): load_json(), save_json(), save_state_if_version_matches()

### Community 142 - "Community 142"
Cohesion: 0.83
Nodes (3): _font(), main(), _wrap()

### Community 143 - "Community 143"
Cohesion: 0.83
Nodes (3): judge_expression(), main(), print_result()

### Community 144 - "Community 144"
Cohesion: 0.83
Nodes (3): judge_with_llm(), main(), print_result()

### Community 145 - "Community 145"
Cohesion: 0.83
Nodes (3): judge_script_quality(), main(), print_result()

### Community 146 - "Community 146"
Cohesion: 0.67
Nodes (2): GenerateSynthesisInputsV3Tests, load_module()

### Community 147 - "Community 147"
Cohesion: 0.67
Nodes (2): load_verify_module(), VerifyV3Tests

### Community 148 - "Community 148"
Cohesion: 0.5
Nodes (1): SchemaV3Tests

### Community 149 - "Community 149"
Cohesion: 0.83
Nodes (3): _get(), main(), _post()

### Community 150 - "Community 150"
Cohesion: 1.0
Nodes (2): main(), run_cmd()

### Community 151 - "Community 151"
Cohesion: 1.0
Nodes (2): _fmt_local_ts(), main()

### Community 152 - "Community 152"
Cohesion: 1.0
Nodes (2): create_video(), get_audio_duration()

### Community 153 - "Community 153"
Cohesion: 0.67
Nodes (0): 

### Community 154 - "Community 154"
Cohesion: 1.0
Nodes (2): parse_speaker_script_v2(), update_storyboard()

### Community 155 - "Community 155"
Cohesion: 0.67
Nodes (0): 

### Community 156 - "Community 156"
Cohesion: 1.0
Nodes (0): 

### Community 157 - "Community 157"
Cohesion: 1.0
Nodes (0): 

### Community 158 - "Community 158"
Cohesion: 1.0
Nodes (0): 

### Community 159 - "Community 159"
Cohesion: 1.0
Nodes (1): Data-report interpretation helpers (manifest QA, future chart binders).

### Community 160 - "Community 160"
Cohesion: 1.0
Nodes (0): 

### Community 161 - "Community 161"
Cohesion: 1.0
Nodes (0): 

### Community 162 - "Community 162"
Cohesion: 1.0
Nodes (0): 

### Community 163 - "Community 163"
Cohesion: 1.0
Nodes (0): 

### Community 164 - "Community 164"
Cohesion: 1.0
Nodes (0): 

### Community 165 - "Community 165"
Cohesion: 1.0
Nodes (1): 403 rate limit returns empty list gracefully.

### Community 166 - "Community 166"
Cohesion: 1.0
Nodes (1): With default max_429_retries=2, should attempt 2 times then raise.

### Community 167 - "Community 167"
Cohesion: 1.0
Nodes (1): 500 errors should still retry up to the full retries count.

### Community 168 - "Community 168"
Cohesion: 1.0
Nodes (1): All CLI tools found, no API keys configured.

### Community 169 - "Community 169"
Cohesion: 1.0
Nodes (1): Some CLI tools missing.

### Community 170 - "Community 170"
Cohesion: 1.0
Nodes (1): API keys in config are reported as present.

### Community 171 - "Community 171"
Cohesion: 1.0
Nodes (1): x_method is 'xai' when XAI_API_KEY is set.

### Community 172 - "Community 172"
Cohesion: 1.0
Nodes (1): x_method is 'cookies' when AUTH_TOKEN + CT0 are set.

### Community 173 - "Community 173"
Cohesion: 1.0
Nodes (1): XAI takes priority over cookies for x_method.

### Community 174 - "Community 174"
Cohesion: 1.0
Nodes (1): x_method is None when no X access configured.

### Community 175 - "Community 175"
Cohesion: 1.0
Nodes (1): Result can be serialized to JSON without errors.

### Community 176 - "Community 176"
Cohesion: 1.0
Nodes (1): Successful device code request returns tuple.

### Community 177 - "Community 177"
Cohesion: 1.0
Nodes (1): HTTP error during code request returns None.

### Community 178 - "Community 178"
Cohesion: 1.0
Nodes (1): Incomplete response (no device_code) returns None.

### Community 179 - "Community 179"
Cohesion: 1.0
Nodes (1): Returns access_token after initial pending then success.

### Community 180 - "Community 180"
Cohesion: 1.0
Nodes (1): Returns None when timeout is exceeded.

### Community 181 - "Community 181"
Cohesion: 1.0
Nodes (1): Returns None on expired_token error.

### Community 182 - "Community 182"
Cohesion: 1.0
Nodes (1): HTTP 400 during polling continues (authorization pending).

### Community 183 - "Community 183"
Cohesion: 1.0
Nodes (1): Returns api_key from profile response.

### Community 184 - "Community 184"
Cohesion: 1.0
Nodes (1): Returns None when api_key is not in the response.

### Community 185 - "Community 185"
Cohesion: 1.0
Nodes (1): HTTP error returns None.

### Community 186 - "Community 186"
Cohesion: 1.0
Nodes (1): Full flow succeeds: start -> poll -> fetch -> return api_key.

### Community 187 - "Community 187"
Cohesion: 1.0
Nodes (1): Device code request fails -> error status.

### Community 188 - "Community 188"
Cohesion: 1.0
Nodes (1): Poll times out -> timeout status with user_code.

### Community 189 - "Community 189"
Cohesion: 1.0
Nodes (1): Auth succeeds but profile fetch fails -> error status.

### Community 190 - "Community 190"
Cohesion: 1.0
Nodes (1): webbrowser.open raises -> flow continues without crashing.

### Community 191 - "Community 191"
Cohesion: 1.0
Nodes (1): Empty verification_uri -> browser not opened.

### Community 192 - "Community 192"
Cohesion: 1.0
Nodes (1): Valid PAT -> returns dict with api_key.

### Community 193 - "Community 193"
Cohesion: 1.0
Nodes (1): HTTP 401 (invalid token) -> returns None.

### Community 194 - "Community 194"
Cohesion: 1.0
Nodes (1): HTTP 422 (insufficient scope) -> returns None.

### Community 195 - "Community 195"
Cohesion: 1.0
Nodes (1): URLError -> returns None.

### Community 196 - "Community 196"
Cohesion: 1.0
Nodes (1): Response without api_key -> returns None.

### Community 197 - "Community 197"
Cohesion: 1.0
Nodes (1): On macOS, pbcopy is called with the user code before browser opens.

### Community 198 - "Community 198"
Cohesion: 1.0
Nodes (1): On Linux, subprocess.run (pbcopy) is not called.

### Community 199 - "Community 199"
Cohesion: 1.0
Nodes (1): pbcopy failing -> flow continues, browser still opens.

### Community 200 - "Community 200"
Cohesion: 1.0
Nodes (1): gh found + valid token + PAT endpoint success -> pat method.

### Community 201 - "Community 201"
Cohesion: 1.0
Nodes (1): gh found + PAT endpoint fails -> falls through to device flow.

### Community 202 - "Community 202"
Cohesion: 1.0
Nodes (1): gh not installed -> straight to device flow.

### Community 203 - "Community 203"
Cohesion: 1.0
Nodes (1): gh exists but not logged in (exit code 1) -> device flow.

### Community 204 - "Community 204"
Cohesion: 1.0
Nodes (1): When cookies are found, results dict includes them.

### Community 205 - "Community 205"
Cohesion: 1.0
Nodes (1): When no cookies found, results dict has empty cookies_found.

### Community 206 - "Community 206"
Cohesion: 1.0
Nodes (1): Cookie extraction raising an exception is handled gracefully.

### Community 207 - "Community 207"
Cohesion: 1.0
Nodes (1): Multiple cookie sources can be found.

### Community 208 - "Community 208"
Cohesion: 1.0
Nodes (1): yt-dlp missing + brew available -> installs via brew.

### Community 209 - "Community 209"
Cohesion: 1.0
Nodes (1): yt-dlp missing + brew missing -> no_homebrew.

### Community 210 - "Community 210"
Cohesion: 1.0
Nodes (1): yt-dlp already installed -> already_installed.

### Community 211 - "Community 211"
Cohesion: 1.0
Nodes (1): brew install yt-dlp fails -> install_failed with stderr.

### Community 212 - "Community 212"
Cohesion: 1.0
Nodes (1): Pipeline.run in mock mode should call _retrieve_stream for X at most 2 times.

### Community 213 - "Community 213"
Cohesion: 1.0
Nodes (1): Phase 2 should call entity_extract on Phase 1 X results, then search_handles.

### Community 214 - "Community 214"
Cohesion: 1.0
Nodes (1): Supplemental items with same URL as Phase 1 should not be duplicated.

### Community 215 - "Community 215"
Cohesion: 1.0
Nodes (1): Sources with < 3 items and no errors should be retried.

### Community 216 - "Community 216"
Cohesion: 1.0
Nodes (1): x_related handles should be searched and added with supplemental-related label.

### Community 217 - "Community 217"
Cohesion: 1.0
Nodes (1): Without x_related, supplemental-related label should not appear.

### Community 218 - "Community 218"
Cohesion: 1.0
Nodes (1): Topic 'Kanye West' with 0 YouTube items should trigger retry.          Previousl

### Community 219 - "Community 219"
Cohesion: 1.0
Nodes (0): 

### Community 220 - "Community 220"
Cohesion: 1.0
Nodes (0): 

## Knowledge Gaps
- **915 isolated node(s):** `执行回归测试          Args:         benchmark_run: 基准 run ID，默认使用 model-first-sample`, `Merged run-level flags (defaults.yaml overridden by run.yaml).`, `speaker_script block: run.yaml overrides config/defaults.yaml.`, `render.image_gen block: run.yaml overrides config/defaults.yaml.`, `render.image_prompt_context block: run.yaml overrides defaults.` (+910 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Community 156`** (2 nodes): `check_deps.py`, `main()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 157`** (2 nodes): `qa_article_integrity.py`, `main()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 158`** (2 nodes): `append_human_feedback.py`, `main()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 159`** (2 nodes): `__init__.py`, `Data-report interpretation helpers (manifest QA, future chart binders).`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 160`** (2 nodes): `validate_dual_assets.py`, `main()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 161`** (2 nodes): `paginate-cursor.js`, `paginateCursor()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 162`** (1 nodes): `generate_audio_v2.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 163`** (1 nodes): `batch_generate_images.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 164`** (1 nodes): `generate_audio_simple.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 165`** (1 nodes): `403 rate limit returns empty list gracefully.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 166`** (1 nodes): `With default max_429_retries=2, should attempt 2 times then raise.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 167`** (1 nodes): `500 errors should still retry up to the full retries count.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 168`** (1 nodes): `All CLI tools found, no API keys configured.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 169`** (1 nodes): `Some CLI tools missing.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 170`** (1 nodes): `API keys in config are reported as present.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 171`** (1 nodes): `x_method is 'xai' when XAI_API_KEY is set.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 172`** (1 nodes): `x_method is 'cookies' when AUTH_TOKEN + CT0 are set.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 173`** (1 nodes): `XAI takes priority over cookies for x_method.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 174`** (1 nodes): `x_method is None when no X access configured.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 175`** (1 nodes): `Result can be serialized to JSON without errors.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 176`** (1 nodes): `Successful device code request returns tuple.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 177`** (1 nodes): `HTTP error during code request returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 178`** (1 nodes): `Incomplete response (no device_code) returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 179`** (1 nodes): `Returns access_token after initial pending then success.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 180`** (1 nodes): `Returns None when timeout is exceeded.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 181`** (1 nodes): `Returns None on expired_token error.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 182`** (1 nodes): `HTTP 400 during polling continues (authorization pending).`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 183`** (1 nodes): `Returns api_key from profile response.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 184`** (1 nodes): `Returns None when api_key is not in the response.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 185`** (1 nodes): `HTTP error returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 186`** (1 nodes): `Full flow succeeds: start -> poll -> fetch -> return api_key.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 187`** (1 nodes): `Device code request fails -> error status.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 188`** (1 nodes): `Poll times out -> timeout status with user_code.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 189`** (1 nodes): `Auth succeeds but profile fetch fails -> error status.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 190`** (1 nodes): `webbrowser.open raises -> flow continues without crashing.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 191`** (1 nodes): `Empty verification_uri -> browser not opened.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 192`** (1 nodes): `Valid PAT -> returns dict with api_key.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 193`** (1 nodes): `HTTP 401 (invalid token) -> returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 194`** (1 nodes): `HTTP 422 (insufficient scope) -> returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 195`** (1 nodes): `URLError -> returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 196`** (1 nodes): `Response without api_key -> returns None.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 197`** (1 nodes): `On macOS, pbcopy is called with the user code before browser opens.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 198`** (1 nodes): `On Linux, subprocess.run (pbcopy) is not called.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 199`** (1 nodes): `pbcopy failing -> flow continues, browser still opens.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 200`** (1 nodes): `gh found + valid token + PAT endpoint success -> pat method.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 201`** (1 nodes): `gh found + PAT endpoint fails -> falls through to device flow.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 202`** (1 nodes): `gh not installed -> straight to device flow.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 203`** (1 nodes): `gh exists but not logged in (exit code 1) -> device flow.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 204`** (1 nodes): `When cookies are found, results dict includes them.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 205`** (1 nodes): `When no cookies found, results dict has empty cookies_found.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 206`** (1 nodes): `Cookie extraction raising an exception is handled gracefully.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 207`** (1 nodes): `Multiple cookie sources can be found.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 208`** (1 nodes): `yt-dlp missing + brew available -> installs via brew.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 209`** (1 nodes): `yt-dlp missing + brew missing -> no_homebrew.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 210`** (1 nodes): `yt-dlp already installed -> already_installed.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 211`** (1 nodes): `brew install yt-dlp fails -> install_failed with stderr.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 212`** (1 nodes): `Pipeline.run in mock mode should call _retrieve_stream for X at most 2 times.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 213`** (1 nodes): `Phase 2 should call entity_extract on Phase 1 X results, then search_handles.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 214`** (1 nodes): `Supplemental items with same URL as Phase 1 should not be duplicated.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 215`** (1 nodes): `Sources with < 3 items and no errors should be retried.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 216`** (1 nodes): `x_related handles should be searched and added with supplemental-related label.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 217`** (1 nodes): `Without x_related, supplemental-related label should not appear.`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 218`** (1 nodes): `Topic 'Kanye West' with 0 YouTube items should trigger retry.          Previousl`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 219`** (1 nodes): `twitter-client-constants.js`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 220`** (1 nodes): `twitter-client-types.js`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HTTPError` connect `Community 0` to `Community 64`?**
  _High betweenness centrality (0.005) - this node is a cross-community bridge._
- **Are the 102 inferred relationships involving `HTTPError` (e.g. with `TestStripHtml` and `TestExtractCoreSubject`) actually correct?**
  _`HTTPError` has 102 INFERRED edges - model-reasoned connections that need verification._
- **What connects `执行回归测试          Args:         benchmark_run: 基准 run ID，默认使用 model-first-sample`, `Merged run-level flags (defaults.yaml overridden by run.yaml).`, `speaker_script block: run.yaml overrides config/defaults.yaml.` to the rest of the system?**
  _915 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.01 - nodes in this community are weakly interconnected._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.03 - nodes in this community are weakly interconnected._
- **Should `Community 2` be split into smaller, more focused modules?**
  _Cohesion score 0.02 - nodes in this community are weakly interconnected._
- **Should `Community 3` be split into smaller, more focused modules?**
  _Cohesion score 0.03 - nodes in this community are weakly interconnected._