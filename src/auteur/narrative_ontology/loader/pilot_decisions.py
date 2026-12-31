"""Editorial proposals for the eight-concept migration. No runtime validation policy."""

# Kind, definition, constitutive test and distinction.
CONCEPTS = {
    "Fact": (
        "fictional state",
        "A proposition accepted as true in the narrative world at a given story time.",
        "Identify the proposition, its temporal scope and the basis for treating it as established.",
        "A character may doubt a fact. Revising the author's account differs from a change inside the world.",
    ),
    "KnowledgeDelta": (
        "epistemic change",
        "A change in what a particular observer knows, suspects, believes or conceals.",
        "Specify the observer, proposition and difference between earlier and later states.",
        "Concealment can change access without changing truth. Reader and character access can diverge or shift at act breaks.",
    ),
    "Clue": (
        "evidential role",
        "Information, an observation or an object that bears on an inquiry.",
        "Identify the question and the inference that the evidence supports or appears to support.",
        "A misleading clue can sustain an inquiry. The beat presenting it and the evidence itself are distinct.",
    ),
    "Revelation": (
        "disclosure",
        "Disclosure of information previously unavailable to a specified recipient.",
        "Identify what becomes available, to whom and when.",
        "A reader can witness another character's discovery of a familiar fact. Disclosure need not produce acknowledgment.",
    ),
    "Setup": (
        "preparatory role",
        "An earlier introduction that prepares an expectation of later development.",
        "Identify the introduced element and what its presentation leads someone to anticipate.",
        "A setup can remain unanswered. Its existence alone does not guarantee delivery.",
    ),
    "Payoff": (
        "delivery role",
        "A development that delivers against something prepared earlier.",
        "Identify the preparation and the respect in which the development answers it.",
        "Delivery may be partial, shared across preparations or unsatisfying to an audience.",
    ),
    "Promise": (
        "expectation",
        "An expectation of future development raised for an audience or between characters.",
        "Identify the holder, anticipated development and relevant horizon.",
        "A promise can evolve into a larger question or receive several deliveries across books.",
    ),
    "EngineMode": (
        "construction choice",
        "A declaration of how progression is intended to continue within an arc, book or series.",
        "Identify the scope and intended pattern of progression, renewal or termination.",
        "Declaring a mode leaves open what actually generates further developments. Nested scopes can use different modes.",
    ),
}

# A missing predicate calls for a descriptive claim with ordered references.
# Preserve source direction, including where the grammatical actor is the target.
EDGES = {
    "Fact_KnowledgeDelta": (
        None,
        "An observer gains, revises or loses access to an established fact.",
        "The fact is the subject of the update and may itself remain unchanged.",
    ),
    "KnowledgeDelta_Character": (
        None,
        "A character's access or belief changes.",
        "Identify the character affected. A reader-only change requires no corresponding character update.",
    ),
    "Clue_MysteryProblem": (
        None,
        "An investigator can draw a relevant inference, even a misleading one.",
        "A clue bears on a possible answer to the mystery. It can support a false lead.",
    ),
    "Clue_Character": (
        None,
        "The character discovers or receives the evidence.",
        "Discovery establishes access and leaves correct interpretation open.",
    ),
    "Revelation_Beat": (
        None,
        "A disclosure is staged as a discrete beat.",
        "The beat locates the disclosure in the presentation.",
    ),
    "Setup_Payoff": (
        "enables",
        "A subsequent development draws on the preparation.",
        "The legacy pairing convention applies when a single corresponding delivery is intended.",
    ),
    "Payoff_Setup": (
        "resolves",
        "The delivery answers the expectation established by the setup.",
        "Check the particular expectation answered. Several preparations may share a delivery.",
    ),
    "Promise_Payoff": (
        "enables",
        "Delivery addresses the expectation within its relevant horizon.",
        "One promise can support successive partial deliveries across books.",
    ),
    "EngineMode_Arc": (
        None,
        "An arc falls within the scope of the mode declaration.",
        "The mode guides whether the arc progresses, renews or resets.",
    ),
}

# Domain, applicability condition, assessment prompt and optional action.
RULES = {
    "fact_change_flags_downstream_staleness": (
        "workflow",
        "An accepted fact has been revised.",
        "Which downstream plans or passages relied on the earlier version?",
        "Surface dependent material for review. Leave its validity and revision to the author.",
    ),
    "knowledge_delta_distinguishes_reader_and_character": (
        "presentation",
        "Information access changes.",
        "Who learns, suspects or conceals what at this point?",
        "Track readers and characters separately. Optional modes include fair_play (reader and protagonist aligned), dramatic_irony (reader knows more) and inverted (reader aligned with an accomplice or pursuer).",
    ),
    "engine_mode_declares_runway_type": (
        "construction",
        "A mode is being selected for a scope.",
        "What sustains the next development and when can it end?",
        "Distinguish finite, renewable, episodic and nested progression where useful.",
    ),
    "promise_tracks_scope_of_payoff": (
        "construction",
        "The intended horizon matters for tracking expectations.",
        "When could this expectation reasonably be answered?",
        "Distinguish chapter, book and series horizons. Record changes to the question.",
    ),
    "clue_relates_to_mystery": (
        "evidence",
        "The detail is offered as evidence in a mystery.",
        "Which inference about the mystery does it support?",
        "Trace the inference, including any deliberate misdirection.",
    ),
    "clue_is_discoverable": (
        "presentation",
        "The selected mystery practice calls for protagonist access.",
        "Could the protagonist encounter the clue in time?",
        "Check opportunity separately from actual discovery and reader access.",
    ),
    "payoff_resolves_setup": (
        "composition",
        "A development is intended as a delivery.",
        "Which earlier preparation does it answer?",
        "Trace each relevant setup and describe any remaining expectation.",
    ),
    "payoff_must_occur_after_setup": (
        "presentation",
        "The selected practice expects preparation before delivery.",
        "Does the audience encounter the preparation before the payoff?",
        "Check presentation order independently of fictional chronology.",
    ),
    "setup_introduces_element": (
        "composition",
        "An introduction is intended to prepare later development.",
        "What expectation is established?",
        "Identify the element whose later use is anticipated.",
    ),
    "setup_must_be_resolved": (
        "composition",
        "The selected practice calls for closure within this scope.",
        "Where is the anticipated delivery?",
        "Check for deferred, shared or deliberately open outcomes before proposing changes.",
    ),
    "revelation_discloses_hidden_info": (
        "presentation",
        "A disclosure is intended for a particular recipient.",
        "What was unavailable to this recipient beforehand?",
        "Compare access before and after disclosure.",
    ),
    "revelation_changes_understanding": (
        "reception",
        "Reinterpretation is an intended effect.",
        "What understanding could change after disclosure?",
        "Distinguish new information from a change of interpretation and from observed audience response.",
    ),
}

# Conditions for the contextual links owned by other catalogs.
INCOMING = {
    "MysteryProblem_Revelation": "Disclosure supplies an answer to the central puzzle.",
    "RedHerring_Clue": "Apparent evidence directs attention toward a misleading inference.",
    "RedHerring_Revelation": "A later disclosure exposes the misleading inference.",
    "InvestigativeArc_Clue": "Discovery of evidence changes the course of the investigation.",
    "BSSPriorClaim_KnowledgeDelta": "Unequal awareness of timing gives an unspoken attachment significance.",
    "BSSPriorClaim_Promise": "A missed opportunity leaves an expectation unresolved.",
    "DeceptionLayer_KnowledgeDelta": "Deception changes access to information for at least one observer.",
    "HiddennessBarrier_KnowledgeDelta": "A change in access depends on the chosen pattern of concealment.",
    "DiscoveryVector_KnowledgeDelta": "A route to discovery produces suspicion or proof.",
    "DramaticIronyWall_KnowledgeDelta": "An update creates or changes the reader's informational advantage.",
    "CounterTrapParanoia_KnowledgeDelta": "New suspicions change how ordinary behavior is interpreted.",
    "ReclamationOrAftermath_Payoff": "The aftermath delivers an anticipated emotional reckoning.",
    "EventCG_Payoff": "A dedicated image presents a prepared moment of delivery.",
    "BranchPoint_KnowledgeDelta": "A choice changes which information becomes available.",
    "StateOverlay_Fact": "The display communicates an established state to the audience.",
    "IntimateSceneFunction_Promise": "The scene delivers a specific expectation of the premise.",
    "SubtextDensity_KnowledgeDelta": "Changed knowledge gives dialogue a second meaning.",
    "NarratorReliability_KnowledgeDelta": "A narrator's perspective changes the reader's inference.",
    "RenewableProgression_Promise": "Meeting one threshold creates a fresh expectation.",
    "NestedSeries_EngineMode": "Inner and outer scopes have separately selected modes.",
    "EscalationTier_EngineMode": "A threshold marks progression within the selected mode.",
    "EscalationCycle_KnowledgeDelta": "Information or interpretation changes between cycles.",
    "Conflict_Payoff": "Settling a conflict delivers against a prepared expectation.",
    "CuckoldryArc_Setup": "The arc introduces an element that prepares a later reveal.",
    "HumiliationProgression_Setup": "Preparation establishes an expectation of escalation.",
    "DesireManipulation_Revelation": "Earlier manipulation becomes known to a recipient.",
}

# Reviewed input fingerprints at 5d14ad9, scoped to the selected records and incident edges.
FINGERPRINTS = {
    "Conflict": "ae3fca239033ff284b664372e59108acb09837b1940f2a7ee2b4ffdca3902bfd",
    "Payoff": "38c65b80c08310fa490754f7604baf59dcdac79f1e70a1b02e5cba8e8f9e77cf",
    "Setup": "8f8f0be9301c398f89a5b1fdd2063cfd9dbe5960c6dfde48099b2b81cc07c6b0",
    "Revelation": "a037dfa8276f61a5492909695314107f3de6d9efad5c095e47095e8aea09446d",
    "IntimateSceneFunction": "002f7a861a582ced56e27eda42e95a18dd1fd7461291fa8cb272424cd8918363",
    "EventCG": "64b1d363bfea9adfdd5d738e8bf389dec538efc63b17260bd3f24d5a276c1076",
    "BranchPoint": "479992ee76c41fddce07f7497673084b01989312097599c382bf91efa5231ec6",
    "StateOverlay": "4700eea730fc43c03c1e18758bc434cf31e4978620f2fe7b821df5ec62e95a25",
    "MysteryProblem": "eee762d817ca647023a03b5eddf2a691e9b3d985cadc7b953b8f2868872c7421",
    "Clue": "2dd4fe4f92600f91efd6eb54d028ceb5ad2e582868a6818f29b5c5b120bbb599",
    "RedHerring": "8bed765afb7c721e06af57a214ad75ce4414e3313d7b3beb9abb21ddda87340c",
    "InvestigativeArc": "a9d2f2eb8a3fd8dc7e054cd07b0e91c60cfd407a749100e33db1a49809ccb657",
    "EngineMode": "813741524da5b945bd747e4b56b26d127514a892c3d05ccd3652b2722113f40a",
    "RenewableProgression": "1ab960bed458b3503a0d55c6f7279e07bcab661d19c4e1aca7d9093bbe291789",
    "NestedSeries": "bf663bad3ddbdb62cd6ec3b994da67d17dae210dac9cf9a5c65b660458fb05ab",
    "Fact": "4bba2deb287a7af64e4f90fc29d52201d89c4f255a64e8482a8a626f5140ee9f",
    "Promise": "da2bcfe480e091b0618e790a53085da93abd133d2a0039198a50df582d5821bd",
    "KnowledgeDelta": "5f0d14acfc6c66ff884345f9494f734c56acc7d5d534cc8828b16ff651123485",
    "EscalationTier": "fa3ea7c84f7fa3a42aa617483f2b4fd9ec2d90c99a9cb856cbaddbeee69b2751",
    "EscalationCycle": "cb494b7dc2db794eb9e7172e7cbe756fa693acde14303e3c9606830297e680d2",
    "CuckoldryArc": "4e5910d7a1ab39f822de70dc3d0d639bd1bce8df5d8050ba5850d5850e879e21",
    "HumiliationProgression": "bc7a7442871ab4d75782bb016df9a342505dc6bf889165b524757a8986bbca98",
    "DesireManipulation": "228ec7fcf2a4eededc2884823bbfc9ef384ed1f8afc41f388295a408a7b40896",
    "BSSPriorClaim": "a4e00a8eb69afbf5411f73133defd0589f05419f4241be598f609af8aa878c6a",
    "DeceptionLayer": "3769f10a508ec47c7ed205bcd2c071340e6f364506d83602dedbcf206f136c34",
    "HiddennessBarrier": "255b53d1eae86334bda105e5da955c49484a9416667f546ddc9fd2d1fee75339",
    "DiscoveryVector": "58bd730c2ed040e0aad79c6be63660389219d847842f367522973f93e50f3c29",
    "DramaticIronyWall": "73666a662bd8397e6d22acbe141f052438eb01b2bf67dc030919873e46fbd238",
    "CounterTrapParanoia": "7b66cebe2c00a59a1fa650f363fc17af06eb0e322cbe1844f1025c2bbaa4f7a0",
    "ReclamationOrAftermath": "5d683bfd5d3dff71c7d6539d2ae8321dc0f40756f6490660cdd7a5147cd436e0",
    "SubtextDensity": "b3a0c7cc8807eb1f108e2792eb7e6453e9b46b9d076592bd70fa5a8c0f7e74fc",
    "NarratorReliability": "5a32ab8f56395652e5c761c5d8a53325325ecd8ae5fccebcd359e20b0c57678e",
}
