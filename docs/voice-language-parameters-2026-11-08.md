# Separate Chinese and Japanese synthesis settings

Baseline: `68ed745`, with shared speed 0.85, added 0.3-second lead-in and +16 dB
output gain. The user requested model defaults for Chinese and unchanged Japanese.

The installed GPT-SoVITS revision `04a44eb977586645f33594b72af13a035a2056c6`
resolves its run defaults in TTS_infer_pack/TTS.py: speed 1.0, cut1, batch size 1,
parallel inference true, return_fragment false, streaming false and seed -1.
Sampling already inherited top_k=15, top_p=1, temperature=1 and repetition_penalty
1.35. Seed -1 chooses a random seed, so Chinese output is not byte-deterministic.

Implementation: voice_service.language_parameters separates zh/ja profiles.
Chinese uses speed 1.0 and leaves other inference controls to upstream defaults;
local silence and gain are both zero. Japanese preserves the prior explicit
inference payload plus the existing private pacing/gain values. language_profiles
holds independently editable speed/lead/gain, with legacy top-level values falling
back only for Japanese. Weights, reference voice, GPU, precision, API, queue and
thirty-second duration/byte checks remain unchanged.

Adjacent spans in the same language share gain processing. Mixed scripts never
apply Japanese amplification to Chinese samples; only the first language supplies
the utterance's lead-in. Pure Japanese retains its previous whole-wave processing.

Validation: 188 voice/service/command/tool/group/private-smoke/greeting tests passed
in 14.02 seconds. Mock engine assertions cover exact Japanese parameters and PCM,
Chinese omitted overrides, independent profile overrides, invalid bounds, mixed
language gain and duration checks. Compilation and diff checks pass. Live local
synthetic before/after Japanese and Chinese WAV checks are recorded in ignored
logs; these verify transport/audio validity and reproducibility, not listening
quality. No QQ test messages are sent.

Rollback: revert this phase and remove language_profiles from the private config
(the legacy Japanese keys are retained), then restart the speech service when
speech owners and GPU are idle. No bridge restart or model routing change is needed.
