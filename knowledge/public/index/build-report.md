# Build report — public zone

- `knowledge/public/index/public-fusion-model.db`: **ok**
- `knowledge/public/index/public-guides.db`: **ok**

## public-fusion-model.db

- Status: **ok**
- Database: `knowledge/public/index/public-fusion-model.db` (36,257,792 bytes, limit 45,000,000)
- AI queue: 0 jobs

### P1 — Tables and Views for HCM (p1-oedmh)

Raw folder: `knowledge/public/raw/oracle-hcm-tables-and-views`. Part number G34735-06, release FA Latest.

| Outcome | Pages |
|---|---:|
| loaded | 5,371 |
| audit-skipped | 345 |
| no-facts | 3 |
| failed | 0 |
| **total** | **5,719** |
| expected (pages.txt) | 5,719 |

| Table | Rows |
|---|---:|
| documents | 1 |
| sections | 5,371 |
| nodes | 176,907 |
| edges | 178,870 |
| fusion_tables | 5,371 |
| fusion_columns | 171,536 |
| fusion_keys | 7,568 |
| fusion_indexes | 11,739 |
| fusion_view_sql | 1,405 |

#### Failures (0)

None.

#### No facts (3)

- `get-help-FA.html` — Get Help: no facts
- `hcm-tables-and-views.html` — HCM Tables and Views: no facts
- `index.html` — Tables and Views for HCM: no facts

#### Audit tables skipped (345)

| Page | Audit table | Base twin |
|---|---|---|
| ancabsagreementplansf-14491.html | ANC_ABS_AGREEMENT_PLANS_F_ | ANC_ABS_AGREEMENT_PLANS_F |
| ancabsenceplansf-4112.html | ANC_ABSENCE_PLANS_F_ | ANC_ABSENCE_PLANS_F |
| ancabsencetypeplansf-32325.html | ANC_ABSENCE_TYPE_PLANS_F_ | ANC_ABSENCE_TYPE_PLANS_F |
| ancabsencetypereasonsf-28108.html | ANC_ABSENCE_TYPE_REASONS_F_ | ANC_ABSENCE_TYPE_REASONS_F |
| ancabsencetyperegionsf-4831.html | ANC_ABSENCE_TYPE_REGIONS_F_ | ANC_ABSENCE_TYPE_REGIONS_F |
| ancabsencetypesf-5097.html | ANC_ABSENCE_TYPES_F_ | ANC_ABSENCE_TYPES_F |
| ancabstypecertsf-29640.html | ANC_ABS_TYPE_CERTS_F_ | ANC_ABS_TYPE_CERTS_F |
| ancabstypergnusagesf-20165.html | ANC_ABS_TYPE_RGN_USAGES_F_ | ANC_ABS_TYPE_RGN_USAGES_F |
| ancaccrualbandsf-19110.html | ANC_ACCRUAL_BANDS_F_ | ANC_ACCRUAL_BANDS_F |
| ancentlbandsdtlf-30725.html | ANC_ENTL_BANDS_DTL_F_ | ANC_ENTL_BANDS_DTL_F |
| ancentlbandsf-22364.html | ANC_ENTL_BANDS_F_ | ANC_ENTL_BANDS_F |
| ancperabsentries-10005.html | ANC_PER_ABS_ENTRIES_ | ANC_PER_ABS_ENTRIES |
| ancperabsentrydtls-31655.html | ANC_PER_ABS_ENTRY_DTLS_ | ANC_PER_ABS_ENTRY_DTLS |
| ancperabsmaternity-20909.html | ANC_PER_ABS_MATERNITY_ | ANC_PER_ABS_MATERNITY |
| ancperabsplanentries-21235.html | ANC_PER_ABS_PLAN_ENTRIES_ | ANC_PER_ABS_PLAN_ENTRIES |
| ancperabsplnsumment-9819.html | ANC_PER_ABS_PLN_SUMM_ENT_ | ANC_PER_ABS_PLN_SUMM_ENT |
| ancperaccrualentries-5084.html | ANC_PER_ACCRUAL_ENTRIES_ | ANC_PER_ACCRUAL_ENTRIES |
| ancperacrlentrydtls-32261.html | ANC_PER_ACRL_ENTRY_DTLS_ | ANC_PER_ACRL_ENTRY_DTLS |
| ancperplanenrollment-17184.html | ANC_PER_PLAN_ENROLLMENT_ | ANC_PER_PLAN_ENROLLMENT |
| ancplaneligprofilesf-26458.html | ANC_PLAN_ELIG_PROFILES_F_ | ANC_PLAN_ELIG_PROFILES_F |
| ancplaneventsf-26607.html | ANC_PLAN_EVENTS_F_ | ANC_PLAN_EVENTS_F |
| anctypeevents-25972.html | ANC_TYPE_EVENTS_ | ANC_TYPE_EVENTS |
| benasgnptnller-3237.html | BEN_ASGN_PTNL_LER_ | BEN_ASGN_PTNL_LER |
| benbillchargedetails-30149.html | BEN_BILL_CHARGE_DETAILS_ | BEN_BILL_CHARGE_DETAILS |
| benbillcharges-9808.html | BEN_BILL_CHARGES_ | BEN_BILL_CHARGES |
| benbillenrtrslt-31266.html | BEN_BILL_ENRT_RSLT_ | BEN_BILL_ENRT_RSLT |
| benbillpayments-22021.html | BEN_BILL_PAYMENTS_ | BEN_BILL_PAYMENTS |
| bencrtordrf-29054.html | BEN_CRT_ORDR_F_ | BEN_CRT_ORDR_F |
| bencrtordrpldpnt-6859.html | BEN_CRT_ORDR_PL_DPNT_ | BEN_CRT_ORDR_PL_DPNT |
| beneligrsltf-23127.html | BEN_ELIG_RSLT_F_ | BEN_ELIG_RSLT_F |
| benperbillinfof-19736.html | BEN_PER_BILL_INFO_F_ | BEN_PER_BILL_INFO_F |
| benperbnftsbalf-6734.html | BEN_PER_BNFTS_BAL_F_ | BEN_PER_BNFTS_BAL_F |
| benperinler-10370.html | BEN_PER_IN_LER_ | BEN_PER_IN_LER |
| benperlehabitscovf-10583.html | BEN_PER_LE_HABITS_COV_F_ | BEN_PER_LE_HABITS_COV_F |
| benplbnf-28718.html | BEN_PL_BNF_ | BEN_PL_BNF |
| benprttenrtrslt-7248.html | BEN_PRTT_ENRT_RSLT_ | BEN_PRTT_ENRT_RSLT |
| benptnllerforper-20949.html | BEN_PTNL_LER_FOR_PER_ | BEN_PTNL_LER_FOR_PER |
| cmpsalary-15473.html | CMP_SALARY_ | CMP_SALARY |
| cmpsalarycomponents-26968.html | CMP_SALARY_COMPONENTS_ | CMP_SALARY_COMPONENTS |
| cmpsalarypaycomponents-17665.html | CMP_SALARY_PAY_COMPONENTS_ | CMP_SALARY_PAY_COMPONENTS |
| cmpsalarysimplecompnts-24063.html | CMP_SALARY_SIMPLE_COMPNTS_ | CMP_SALARY_SIMPLE_COMPNTS |
| faideeplinksb-30751.html | FAI_DEEP_LINKS_B_ | FAI_DEEP_LINKS_B |
| faideeplinkstl-4984.html | FAI_DEEP_LINKS_TL_ | FAI_DEEP_LINKS_TL |
| faisupptobjectsb-16695.html | FAI_SUPPT_OBJECTS_B_ | FAI_SUPPT_OBJECTS_B |
| faisupptobjectstl-21771.html | FAI_SUPPT_OBJECTS_TL_ | FAI_SUPPT_OBJECTS_TL |
| faitopicsb-8402.html | FAI_TOPICS_B_ | FAI_TOPICS_B |
| faitopicstl-6321.html | FAI_TOPICS_TL_ | FAI_TOPICS_TL |
| faiworkflowsb-23117.html | FAI_WORKFLOWS_B_ | FAI_WORKFLOWS_B |
| faiworkflowstl-21805.html | FAI_WORKFLOWS_TL_ | FAI_WORKFLOWS_TL |
| hnsactions-20636.html | HNS_ACTIONS_ | HNS_ACTIONS |
| hnsairqualityevtdetail-26588.html | HNS_AIR_QUALITY_EVT_DETAIL_ | HNS_AIR_QUALITY_EVT_DETAIL |
| hnsconfigb-5867.html | HNS_CONFIG_B_ | HNS_CONFIG_B |
| hnsconfigtl-20299.html | HNS_CONFIG_TL_ | HNS_CONFIG_TL |
| hnsergonomicevtdetail-30412.html | HNS_ERGONOMIC_EVT_DETAIL_ | HNS_ERGONOMIC_EVT_DETAIL |
| hnsfireinceventdetail-6654.html | HNS_FIRE_INC_EVENT_DETAIL_ | HNS_FIRE_INC_EVENT_DETAIL |
| hnsincidentagenciesdtl-27795.html | HNS_INCIDENT_AGENCIES_DTL_ | HNS_INCIDENT_AGENCIES_DTL |
| hnsincidentsdetail-26471.html | HNS_INCIDENTS_DETAIL_ | HNS_INCIDENTS_DETAIL |
| hnsincidentssummary-9510.html | HNS_INCIDENTS_SUMMARY_ | HNS_INCIDENTS_SUMMARY |
| hnsincidentwitnesses-10888.html | HNS_INCIDENT_WITNESSES_ | HNS_INCIDENT_WITNESSES |
| hnsinjuredpersonabsences-6029.html | HNS_INJURED_PERSON_ABSENCES_ | HNS_INJURED_PERSON_ABSENCES |
| hnsinjuredpersonparts-4951.html | HNS_INJURED_PERSON_PARTS_ | HNS_INJURED_PERSON_PARTS |
| hnsinjuredpersons-12035.html | HNS_INJURED_PERSONS_ | HNS_INJURED_PERSONS |
| hnsinjuredpersonssummary-9211.html | HNS_INJURED_PERSONS_SUMMARY_ | HNS_INJURED_PERSONS_SUMMARY |
| hnsinjuredpersontreatments-12901.html | HNS_INJURED_PERSON_TREATMENTS_ | HNS_INJURED_PERSON_TREATMENTS |
| hnsinvestfindings-11149.html | HNS_INVEST_FINDINGS_ | HNS_INVEST_FINDINGS |
| hnsinvestigationssummary-24480.html | HNS_INVESTIGATIONS_SUMMARY_ | HNS_INVESTIGATIONS_SUMMARY |
| hnsinvestrecommends-8968.html | HNS_INVEST_RECOMMENDS_ | HNS_INVEST_RECOMMENDS |
| hnsissueevtdetail-29363.html | HNS_ISSUE_EVT_DETAIL_ | HNS_ISSUE_EVT_DETAIL |
| hnsloststlndevsecevt-29527.html | HNS_LOST_STLN_DEV_SEC_EVT_ | HNS_LOST_STLN_DEV_SEC_EVT |
| hnsnearmissevtdetail-21180.html | HNS_NEAR_MISS_EVT_DETAIL_ | HNS_NEAR_MISS_EVT_DETAIL |
| hnsnotes-12891.html | HNS_NOTES_ | HNS_NOTES |
| hnsnoticevioevtdetail-10048.html | HNS_NOTICE_VIO_EVT_DETAIL_ | HNS_NOTICE_VIO_EVT_DETAIL |
| hnsotherdatasecevt-3980.html | HNS_OTHER_DATA_SEC_EVT_ | HNS_OTHER_DATA_SEC_EVT |
| hnspersons-29823.html | HNS_PERSONS_ | HNS_PERSONS |
| hnspropdamageevtdetail-15386.html | HNS_PROP_DAMAGE_EVT_DETAIL_ | HNS_PROP_DAMAGE_EVT_DETAIL |
| hnsrelatedincidents-27231.html | HNS_RELATED_INCIDENTS_ | HNS_RELATED_INCIDENTS |
| hnsriskassessments-12921.html | HNS_RISK_ASSESSMENTS_ | HNS_RISK_ASSESSMENTS |
| hnsspillrelevtdetail-27166.html | HNS_SPILL_REL_EVT_DETAIL_ | HNS_SPILL_REL_EVT_DETAIL |
| hnsstakeholders-10425.html | HNS_STAKEHOLDERS_ | HNS_STAKEHOLDERS |
| hnssuggimprovevtdetail-20453.html | HNS_SUGG_IMPROV_EVT_DETAIL_ | HNS_SUGG_IMPROV_EVT_DETAIL |
| hnssuspiciousactsecevt-21892.html | HNS_SUSPICIOUS_ACT_SEC_EVT_ | HNS_SUSPICIOUS_ACT_SEC_EVT |
| hnsunauthdaccesssecevt-3136.html | HNS_UNAUTHD_ACCESS_SEC_EVT_ | HNS_UNAUTHD_ACCESS_SEC_EVT |
| hnsunsafeactevtdetail-26414.html | HNS_UNSAFE_ACT_EVT_DETAIL_ | HNS_UNSAFE_ACT_EVT_DETAIL |
| hnsunsafecondevtdetail-3383.html | HNS_UNSAFE_COND_EVT_DETAIL_ | HNS_UNSAFE_COND_EVT_DETAIL |
| hnsvehinceventdetail-32375.html | HNS_VEH_INC_EVENT_DETAIL_ | HNS_VEH_INC_EVENT_DETAIL |
| hnsvehinceventpassengers-11279.html | HNS_VEH_INC_EVENT_PASSENGERS_ | HNS_VEH_INC_EVENT_PASSENGERS |
| hnsvehinceventsummary-13214.html | HNS_VEH_INC_EVENT_SUMMARY_ | HNS_VEH_INC_EVENT_SUMMARY |
| hracheckinmeetings-9643.html | HRA_CHECK_IN_MEETINGS_ | HRA_CHECK_IN_MEETINGS |
| hradiscussiontopics-14400.html | HRA_DISCUSSION_TOPICS_ | HRA_DISCUSSION_TOPICS |
| hraevalitems-8689.html | HRA_EVAL_ITEMS_ | HRA_EVAL_ITEMS |
| hraevalparticipants-20023.html | HRA_EVAL_PARTICIPANTS_ | HRA_EVAL_PARTICIPANTS |
| hraevalratings-9785.html | HRA_EVAL_RATINGS_ | HRA_EVAL_RATINGS |
| hraevalsections-18637.html | HRA_EVAL_SECTIONS_ | HRA_EVAL_SECTIONS |
| hraevalsteps-15025.html | HRA_EVAL_STEPS_ | HRA_EVAL_STEPS |
| hraevaluations-14638.html | HRA_EVALUATIONS_ | HRA_EVALUATIONS |
| hrallorganizationunitsf-24186.html | HR_ALL_ORGANIZATION_UNITS_F_ | HR_ALL_ORGANIZATION_UNITS_F |
| hrallpositionsf-11961.html | HR_ALL_POSITIONS_F_ | HR_ALL_POSITIONS_F |
| hrallpositionsftl-13398.html | HR_ALL_POSITIONS_F_TL_ | HR_ALL_POSITIONS_F_TL |
| hrcdlborolemap-14631.html | HRC_DL_BO_ROLE_MAP_ | HRC_DL_BO_ROLE_MAP |
| hrcdlparameteroverrides-10008.html | HRC_DL_PARAMETER_OVERRIDES_ | HRC_DL_PARAMETER_OVERRIDES |
| hrcsdllayoutrolemap-22125.html | HRC_SDL_LAYOUT_ROLE_MAP_ | HRC_SDL_LAYOUT_ROLE_MAP |
| hrctxnsecprofentry-4687.html | HRC_TXN_SEC_PROF_ENTRY_ | HRC_TXN_SEC_PROF_ENTRY |
| hrctxnsecprofile-21317.html | HRC_TXN_SEC_PROFILE_ | HRC_TXN_SEC_PROFILE |
| hrctxnsecprofsubcat-31610.html | HRC_TXN_SEC_PROF_SUB_CAT_ | HRC_TXN_SEC_PROF_SUB_CAT |
| hrctxntacalertrecipient-13175.html | HRC_TXN_TAC_ALERT_RECIPIENT_ | HRC_TXN_TAC_ALERT_RECIPIENT |
| hrdocumentdeliveryprefs-3272.html | HR_DOCUMENT_DELIVERY_PREFS_ | HR_DOCUMENT_DELIVERY_PREFS |
| hrdocumentsofrecord-26914.html | HR_DOCUMENTS_OF_RECORD_ | HR_DOCUMENTS_OF_RECORD |
| hrgenaiagentsb-3367.html | HR_GEN_AI_AGENTS_B_ | HR_GEN_AI_AGENTS_B |
| hrgenaiagentstl-29473.html | HR_GEN_AI_AGENTS_TL_ | HR_GEN_AI_AGENTS_TL |
| hrgenaitoolsb-9859.html | HR_GEN_AI_TOOLS_B_ | HR_GEN_AI_TOOLS_B |
| hrgenaitoolstl-16382.html | HR_GEN_AI_TOOLS_TL_ | HR_GEN_AI_TOOLS_TL |
| hrggoalactions-24732.html | HRG_GOAL_ACTIONS_ | HRG_GOAL_ACTIONS |
| hrggoalmeasurements-23148.html | HRG_GOAL_MEASUREMENTS_ | HRG_GOAL_MEASUREMENTS |
| hrggoalplangoals-25547.html | HRG_GOAL_PLAN_GOALS_ | HRG_GOAL_PLAN_GOALS |
| hrggoals-21875.html | HRG_GOALS_ | HRG_GOALS |
| hrmplancandidates-21552.html | HRM_PLAN_CANDIDATES_ | HRM_PLAN_CANDIDATES |
| hrmpoolsecprofbusunits-23733.html | HRM_POOL_SEC_PROF_BUS_UNITS_ | HRM_POOL_SEC_PROF_BUS_UNITS |
| hrmpoolsecprofdepartments-22010.html | HRM_POOL_SEC_PROF_DEPARTMENTS_ | HRM_POOL_SEC_PROF_DEPARTMENTS |
| hrmpoolsecprofjobfamilie-23338.html | HRM_POOL_SEC_PROF_JOB_FAMILIE_ | HRM_POOL_SEC_PROF_JOB_FAMILIES |
| hrmpoolsecurityprofiles-30723.html | HRM_POOL_SECURITY_PROFILES_ | HRM_POOL_SECURITY_PROFILES |
| hrorganizationinformationf-10295.html | HR_ORGANIZATION_INFORMATION_F_ | HR_ORGANIZATION_INFORMATION_F |
| hrorganizationunitsftl-9344.html | HR_ORGANIZATION_UNITS_F_TL_ | HR_ORGANIZATION_UNITS_F_TL |
| hrorgunitclassificationsf-12000.html | HR_ORG_UNIT_CLASSIFICATIONS_F_ | HR_ORG_UNIT_CLASSIFICATIONS_F |
| hrqqstnresponsedetails-25941.html | HRQ_QSTN_RESPONSE_DETAILS_ | HRQ_QSTN_RESPONSE_DETAILS |
| hrqqstnresponses-31698.html | HRQ_QSTN_RESPONSES_ | HRQ_QSTN_RESPONSES |
| hrqqstnrparticipants-6202.html | HRQ_QSTNR_PARTICIPANTS_ | HRQ_QSTNR_PARTICIPANTS |
| hrqqstnrresponses-25614.html | HRQ_QSTNR_RESPONSES_ | HRQ_QSTNR_RESPONSES |
| hrtaccomplishmentitemsv-23372.html | HRT_ACCOMPLISHMENT_ITEMS_V_ | HRT_ACCOMPLISHMENT_ITEMS_V |
| hrtadvreadinessitemsv-14472.html | HRT_ADV_READINESS_ITEMS_V_ | HRT_ADV_READINESS_ITEMS_V |
| hrtareaofstudyitemsv-29999.html | HRT_AREA_OF_STUDY_ITEMS_V_ | HRT_AREA_OF_STUDY_ITEMS_V |
| hrtcareerpotentialitemsv-17069.html | HRT_CAREER_POTENTIAL_ITEMS_V_ | HRT_CAREER_POTENTIAL_ITEMS_V |
| hrtcertificationitemsv-16620.html | HRT_CERTIFICATION_ITEMS_V_ | HRT_CERTIFICATION_ITEMS_V |
| hrtcompetencyitemsv-31663.html | HRT_COMPETENCY_ITEMS_V_ | HRT_COMPETENCY_ITEMS_V |
| hrtcontentitemsb-10052.html | HRT_CONTENT_ITEMS_B_ | HRT_CONTENT_ITEMS_B |
| hrtcontentitemstl-24390.html | HRT_CONTENT_ITEMS_TL_ | HRT_CONTENT_ITEMS_TL |
| hrtcustomratingitemsv-19028.html | HRT_CUSTOM_RATING_ITEMS_V_ | HRT_CUSTOM_RATING_ITEMS_V |
| hrteducationitemsv-22672.html | HRT_EDUCATION_ITEMS_V_ | HRT_EDUCATION_ITEMS_V |
| hrthonoritemsv-27666.html | HRT_HONOR_ITEMS_V_ | HRT_HONOR_ITEMS_V |
| hrtlanguageitemsv-16788.html | HRT_LANGUAGE_ITEMS_V_ | HRT_LANGUAGE_ITEMS_V |
| hrtmembershipitemsv-18501.html | HRT_MEMBERSHIP_ITEMS_V_ | HRT_MEMBERSHIP_ITEMS_V |
| hrtnotes-31098.html | HRT_NOTES_ | HRT_NOTES |
| hrtperfratingitemsv-26496.html | HRT_PERF_RATING_ITEMS_V_ | HRT_PERF_RATING_ITEMS_V |
| hrtpoolmembers-14017.html | HRT_POOL_MEMBERS_ | HRT_POOL_MEMBERS |
| hrtprevemploymentitemsv-13918.html | HRT_PREV_EMPLOYMENT_ITEMS_V_ | HRT_PREV_EMPLOYMENT_ITEMS_V |
| hrtprofileitems-16197.html | HRT_PROFILE_ITEMS_ | HRT_PROFILE_ITEMS |
| hrtprofilekeywords-3231.html | HRT_PROFILE_KEYWORDS_ | HRT_PROFILE_KEYWORDS |
| hrtprofilepreferences-15222.html | HRT_PROFILE_PREFERENCES_ | HRT_PROFILE_PREFERENCES |
| hrtprofiletags-32074.html | HRT_PROFILE_TAGS_ | HRT_PROFILE_TAGS |
| hrtprofiletpscprpb-24422.html | HRT_PROFILE_TP_SC_PRP_B_ | HRT_PROFILE_TP_SC_PRP_B |
| hrtprofiletpscprptl-30780.html | HRT_PROFILE_TP_SC_PRP_TL_ | HRT_PROFILE_TP_SC_PRP_TL |
| hrtratinglevelsb-24656.html | HRT_RATING_LEVELS_B_ | HRT_RATING_LEVELS_B |
| hrtratinglevelstl-28895.html | HRT_RATING_LEVELS_TL_ | HRT_RATING_LEVELS_TL |
| hrtratingmodelsb-8422.html | HRT_RATING_MODELS_B_ | HRT_RATING_MODELS_B |
| hrtratingmodelstl-18820.html | HRT_RATING_MODELS_TL_ | HRT_RATING_MODELS_TL |
| hrtskillsitemsv-13902.html | HRT_SKILLS_ITEMS_V_ | HRT_SKILLS_ITEMS_V |
| hrtspecialprojectitemsv-32256.html | HRT_SPECIAL_PROJECT_ITEMS_V_ | HRT_SPECIAL_PROJECT_ITEMS_V |
| hrttalentratingitemsv-15237.html | HRT_TALENT_RATING_ITEMS_V_ | HRT_TALENT_RATING_ITEMS_V |
| hrtworkpreferenceitemsv-4325.html | HRT_WORK_PREFERENCE_ITEMS_V_ | HRT_WORK_PREFERENCE_ITEMS_V |
| htscoreworkshiftranges-8941.html | HTS_CORE_WORK_SHIFT_RANGES_ | HTS_CORE_WORK_SHIFT_RANGES |
| htscoreworkshifts-18165.html | HTS_CORE_WORK_SHIFTS_ | HTS_CORE_WORK_SHIFTS |
| htsglobalsetupsb-30136.html | HTS_GLOBAL_SETUPS_B_ | HTS_GLOBAL_SETUPS_B |
| htsglobalsetupstl-29110.html | HTS_GLOBAL_SETUPS_TL_ | HTS_GLOBAL_SETUPS_TL |
| htsschedprofilecovintvls-19077.html | HTS_SCHED_PROFILE_COV_INTVLS_ | HTS_SCHED_PROFILE_COV_INTVLS |
| htsschedprofilefloats-30716.html | HTS_SCHED_PROFILE_FLOATS_ | HTS_SCHED_PROFILE_FLOATS |
| htsschedprofilemanagers-21680.html | HTS_SCHED_PROFILE_MANAGERS_ | HTS_SCHED_PROFILE_MANAGERS |
| htsschedprofileopporgrps-29742.html | HTS_SCHED_PROFILE_OPPOR_GRPS_ | HTS_SCHED_PROFILE_OPPOR_GRPS |
| htsschedprofileprsnfltrs-29856.html | HTS_SCHED_PROFILE_PRSN_FLTRS_ | HTS_SCHED_PROFILE_PRSN_FLTRS |
| htsschedprofilerotations-24215.html | HTS_SCHED_PROFILE_ROTATIONS_ | HTS_SCHED_PROFILE_ROTATIONS |
| htsschedprofilertngrps-8459.html | HTS_SCHED_PROFILE_RTN_GRPS_ | HTS_SCHED_PROFILE_RTN_GRPS |
| htsschedprofilerules-27737.html | HTS_SCHED_PROFILE_RULES_ | HTS_SCHED_PROFILE_RULES |
| htsschedprofilerulesets-5005.html | HTS_SCHED_PROFILE_RULE_SETS_ | HTS_SCHED_PROFILE_RULE_SETS |
| htsschedprofileshifts-28175.html | HTS_SCHED_PROFILE_SHIFTS_ | HTS_SCHED_PROFILE_SHIFTS |
| htsschedprofileunitprefs-29187.html | HTS_SCHED_PROFILE_UNIT_PREFS_ | HTS_SCHED_PROFILE_UNIT_PREFS |
| htsschedprofileunits-14247.html | HTS_SCHED_PROFILE_UNITS_ | HTS_SCHED_PROFILE_UNITS |
| htsschedulegenprofilesb-22396.html | HTS_SCHEDULE_GEN_PROFILES_B_ | HTS_SCHEDULE_GEN_PROFILES_B |
| htsschedulegenprofilestl-17124.html | HTS_SCHEDULE_GEN_PROFILES_TL_ | HTS_SCHEDULE_GEN_PROFILES_TL |
| htsschedules-9221.html | HTS_SCHEDULES_ | HTS_SCHEDULES |
| htsscheduleshiftdetails-7407.html | HTS_SCHEDULE_SHIFT_DETAILS_ | HTS_SCHEDULE_SHIFT_DETAILS |
| htsscheduleshifts-26162.html | HTS_SCHEDULE_SHIFTS_ | HTS_SCHEDULE_SHIFTS |
| htsshiftsb-21399.html | HTS_SHIFTS_B_ | HTS_SHIFTS_B |
| htsshiftstl-10645.html | HTS_SHIFTS_TL_ | HTS_SHIFTS_TL |
| htsstaffgrids-19970.html | HTS_STAFF_GRIDS_ | HTS_STAFF_GRIDS |
| htsstaffgridvalues-32179.html | HTS_STAFF_GRID_VALUES_ | HTS_STAFF_GRID_VALUES |
| htsstaffingvolumes-19616.html | HTS_STAFFING_VOLUMES_ | HTS_STAFFING_VOLUMES |
| htsstaffplangridconfigs-32478.html | HTS_STAFF_PLAN_GRID_CONFIGS_ | HTS_STAFF_PLAN_GRID_CONFIGS |
| htsstaffplangrids-9797.html | HTS_STAFF_PLAN_GRIDS_ | HTS_STAFF_PLAN_GRIDS |
| htsstaffplanjobs-21893.html | HTS_STAFF_PLAN_JOBS_ | HTS_STAFF_PLAN_JOBS |
| htsstaffplans-14349.html | HTS_STAFF_PLANS_ | HTS_STAFF_PLANS |
| htsworkloadplans-3390.html | HTS_WORKLOAD_PLANS_ | HTS_WORKLOAD_PLANS |
| htsworkpatternassignments-5320.html | HTS_WORK_PATTERN_ASSIGNMENTS_ | HTS_WORK_PATTERN_ASSIGNMENTS |
| htsworkpatternbreaks-5311.html | HTS_WORK_PATTERN_BREAKS_ | HTS_WORK_PATTERN_BREAKS |
| htsworkpatternbreakstl-30989.html | HTS_WORK_PATTERN_BREAKS_TL_ | HTS_WORK_PATTERN_BREAKS_TL |
| htsworkpatternsb-18164.html | HTS_WORK_PATTERNS_B_ | HTS_WORK_PATTERNS_B |
| htsworkpatternshifts-7154.html | HTS_WORK_PATTERN_SHIFTS_ | HTS_WORK_PATTERN_SHIFTS |
| htsworkpatternstl-28912.html | HTS_WORK_PATTERNS_TL_ | HTS_WORK_PATTERNS_TL |
| hwmgrpmembersf-30667.html | HWM_GRP_MEMBERS_F_ | HWM_GRP_MEMBERS_F |
| hwmpertzoverrides-21690.html | HWM_PER_TZ_OVERRIDES_ | HWM_PER_TZ_OVERRIDES |
| hwractmsrsteps-12649.html | HWR_ACT_MSR_STEPS_ | HWR_ACT_MSR_STEPS |
| hwrwlnsuser-23822.html | HWR_WLNS_USER_ | HWR_WLNS_USER |
| irccandpoolmembers-8405.html | IRC_CAND_POOL_MEMBERS_ | IRC_CAND_POOL_MEMBERS |
| ircdescriptionsb-27498.html | IRC_DESCRIPTIONS_B_ | IRC_DESCRIPTIONS_B |
| ircdescriptionstl-30766.html | IRC_DESCRIPTIONS_TL_ | IRC_DESCRIPTIONS_TL |
| ircdescversionsb-27732.html | IRC_DESC_VERSIONS_B_ | IRC_DESC_VERSIONS_B |
| ircdescversionstl-11871.html | IRC_DESC_VERSIONS_TL_ | IRC_DESC_VERSIONS_TL |
| ircliactivationconfig-5858.html | IRC_LI_ACTIVATION_CONFIG_ | IRC_LI_ACTIVATION_CONFIG |
| ircpublishedjobs-31339.html | IRC_PUBLISHED_JOBS_ | IRC_PUBLISHED_JOBS |
| ircrequisitionsb-12012.html | IRC_REQUISITIONS_B_ | IRC_REQUISITIONS_B |
| ircrequisitionstl-20188.html | IRC_REQUISITIONS_TL_ | IRC_REQUISITIONS_TL |
| payassignedpayrollsdn-18037.html | PAY_ASSIGNED_PAYROLLS_DN_ | PAY_ASSIGNED_PAYROLLS_DN |
| payassignedpayrollsf-23507.html | PAY_ASSIGNED_PAYROLLS_F_ | PAY_ASSIGNED_PAYROLLS_F |
| paycostallocaccounts-31263.html | PAY_COST_ALLOC_ACCOUNTS_ | PAY_COST_ALLOC_ACCOUNTS |
| paycostallocationsf-12844.html | PAY_COST_ALLOCATIONS_F_ | PAY_COST_ALLOCATIONS_F |
| paycostinfof-22057.html | PAY_COST_INFO_F_ | PAY_COST_INFO_F |
| paydircardcomponentsf-11296.html | PAY_DIR_CARD_COMPONENTS_F_ | PAY_DIR_CARD_COMPONENTS_F |
| paydircardsf-13454.html | PAY_DIR_CARDS_F_ | PAY_DIR_CARDS_F |
| paydircompdetailsf-14103.html | PAY_DIR_COMP_DETAILS_F_ | PAY_DIR_COMP_DETAILS_F |
| paydirrepcardsf-23522.html | PAY_DIR_REP_CARDS_F_ | PAY_DIR_REP_CARDS_F |
| paydirrepcardusagesf-31652.html | PAY_DIR_REP_CARD_USAGES_F_ | PAY_DIR_REP_CARD_USAGES_F |
| payelemententriesf-20322.html | PAY_ELEMENT_ENTRIES_F_ | PAY_ELEMENT_ENTRIES_F |
| payelemententryvaluesf-27695.html | PAY_ELEMENT_ENTRY_VALUES_F_ | PAY_ELEMENT_ENTRY_VALUES_F |
| payelesecuritydetails-17251.html | PAY_ELE_SECURITY_DETAILS_ | PAY_ELE_SECURITY_DETAILS |
| payelesecurityprofiles-26871.html | PAY_ELE_SECURITY_PROFILES_ | PAY_ELE_SECURITY_PROFILES |
| payflwsecurityprofilepays-13049.html | PAY_FLW_SECURITY_PROFILE_PAYS_ | PAY_FLW_SECURITY_PROFILE_PAYS |
| payflwsecurityprofiles-4617.html | PAY_FLW_SECURITY_PROFILES_ | PAY_FLW_SECURITY_PROFILES |
| payoldrangeitemsf-20650.html | PAY_OLD_RANGE_ITEMS_F_ | PAY_OLD_RANGE_ITEMS_F |
| payoldvaluedefnsf-28345.html | PAY_OLD_VALUE_DEFNS_F_ | PAY_OLD_VALUE_DEFNS_F |
| paypaysecurityprofilepays-16115.html | PAY_PAY_SECURITY_PROFILE_PAYS_ | PAY_PAY_SECURITY_PROFILE_PAYS |
| paypaysecurityprofiles-27335.html | PAY_PAY_SECURITY_PROFILES_ | PAY_PAY_SECURITY_PROFILES |
| paypersonpaymethodsf-3860.html | PAY_PERSON_PAY_METHODS_F_ | PAY_PERSON_PAY_METHODS_F |
| peractionoccurrences-16580.html | PER_ACTION_OCCURRENCES_ | PER_ACTION_OCCURRENCES |
| peraddressesf-25809.html | PER_ADDRESSES_F_ | PER_ADDRESSES_F |
| perallassignmentsm-29362.html | PER_ALL_ASSIGNMENTS_M_ | PER_ALL_ASSIGNMENTS_M |
| perallocatedchecklists-3447.html | PER_ALLOCATED_CHECKLISTS_ | PER_ALLOCATED_CHECKLISTS |
| perallocatedcheckliststl-16409.html | PER_ALLOCATED_CHECKLISTS_TL_ | PER_ALLOCATED_CHECKLISTS_TL |
| perallocatedtasks-24933.html | PER_ALLOCATED_TASKS_ | PER_ALLOCATED_TASKS |
| perallocatedtaskstl-9445.html | PER_ALLOCATED_TASKS_TL_ | PER_ALLOCATED_TASKS_TL |
| perallpeoplef-10472.html | PER_ALL_PEOPLE_F_ | PER_ALL_PEOPLE_F |
| perasgeligiblejobs-7677.html | PER_ASG_ELIGIBLE_JOBS_ | PER_ASG_ELIGIBLE_JOBS |
| perasgpropagateupdates-17853.html | PER_ASG_PROPAGATE_UPDATES_ | PER_ASG_PROPAGATE_UPDATES |
| perassigngradestepsf-30468.html | PER_ASSIGN_GRADE_STEPS_F_ | PER_ASSIGN_GRADE_STEPS_F |
| perassignmentextrainfom-16394.html | PER_ASSIGNMENT_EXTRA_INFO_M_ | PER_ASSIGNMENT_EXTRA_INFO_M |
| perassignmentnotes-8575.html | PER_ASSIGNMENT_NOTES_ | PER_ASSIGNMENT_NOTES |
| perassignmentsupervisorsf-27206.html | PER_ASSIGNMENT_SUPERVISORS_F_ | PER_ASSIGNMENT_SUPERVISORS_F |
| perassignworkmeasuresf-4501.html | PER_ASSIGN_WORK_MEASURES_F_ | PER_ASSIGN_WORK_MEASURES_F |
| perchecklistsb-31303.html | PER_CHECKLISTS_B_ | PER_CHECKLISTS_B |
| percheckliststl-15325.html | PER_CHECKLISTS_TL_ | PER_CHECKLISTS_TL |
| percitizenships-11032.html | PER_CITIZENSHIPS_ | PER_CITIZENSHIPS |
| percontactrelshipsf-13827.html | PER_CONTACT_RELSHIPS_F_ | PER_CONTACT_RELSHIPS_F |
| percontractsf-30291.html | PER_CONTRACTS_F_ | PER_CONTRACTS_F |
| percountrysecprofcountrie-3764.html | PER_COUNTRY_SEC_PROF_COUNTRIE_ | PER_COUNTRY_SEC_PROF_COUNTRIES |
| percountrysecurityprofiles-22083.html | PER_COUNTRY_SECURITY_PROFILES_ | PER_COUNTRY_SECURITY_PROFILES |
| perdatasecprocessdtls-11459.html | PER_DATA_SEC_PROCESS_DTLS_ | PER_DATA_SEC_PROCESS_DTLS |
| perdelegatedroles-13689.html | PER_DELEGATED_ROLES_ | PER_DELEGATED_ROLES |
| perdisabilitiesf-21363.html | PER_DISABILITIES_F_ | PER_DISABILITIES_F |
| perdoctypesecprofdoctype-6191.html | PER_DOC_TYPE_SEC_PROF_DOCTYPE_ | PER_DOC_TYPE_SEC_PROF_DOCTYPES |
| perdoctypesecurityprofile-23000.html | PER_DOC_TYPE_SECURITY_PROFILE_ | PER_DOC_TYPE_SECURITY_PROFILES |
| perdriverslicenses-5574.html | PER_DRIVERS_LICENSES_ | PER_DRIVERS_LICENSES |
| peremailaddresses-28280.html | PER_EMAIL_ADDRESSES_ | PER_EMAIL_ADDRESSES |
| peremplconfigurations-30354.html | PER_EMPL_CONFIGURATIONS_ | PER_EMPL_CONFIGURATIONS |
| perethnicities-18443.html | PER_ETHNICITIES_ | PER_ETHNICITIES |
| perexclusionruledtls-18011.html | PER_EXCLUSION_RULE_DTLS_ | PER_EXCLUSION_RULE_DTLS |
| perexclusionrules-17955.html | PER_EXCLUSION_RULES_ | PER_EXCLUSION_RULES |
| pergendataroleprofiles-11653.html | PER_GEN_DATA_ROLE_PROFILES_ | PER_GEN_DATA_ROLE_PROFILES |
| pergenerateddataroles-31411.html | PER_GENERATED_DATA_ROLES_ | PER_GENERATED_DATA_ROLES |
| pergradeladdersf-30584.html | PER_GRADE_LADDERS_F_ | PER_GRADE_LADDERS_F |
| pergradeladdersftl-25109.html | PER_GRADE_LADDERS_F_TL_ | PER_GRADE_LADDERS_F_TL |
| pergradesf-15900.html | PER_GRADES_F_ | PER_GRADES_F |
| pergradesftl-31994.html | PER_GRADES_F_TL_ | PER_GRADES_F_TL |
| pergradesinladdersf-15348.html | PER_GRADES_IN_LADDERS_F_ | PER_GRADES_IN_LADDERS_F |
| pergradestepsf-6337.html | PER_GRADE_STEPS_F_ | PER_GRADE_STEPS_F |
| pergradestepsftl-12240.html | PER_GRADE_STEPS_F_TL_ | PER_GRADE_STEPS_F_TL |
| perimages-13816.html | PER_IMAGES_ | PER_IMAGES |
| perjobevaluations-12227.html | PER_JOB_EVALUATIONS_ | PER_JOB_EVALUATIONS |
| perjobextrainfof-26609.html | PER_JOB_EXTRA_INFO_F_ | PER_JOB_EXTRA_INFO_F |
| perjobfamilyf-3953.html | PER_JOB_FAMILY_F_ | PER_JOB_FAMILY_F |
| perjobfamilyftl-32566.html | PER_JOB_FAMILY_F_TL_ | PER_JOB_FAMILY_F_TL |
| perjobfamilysubfamiliesf-12862.html | PER_JOB_FAMILY_SUB_FAMILIES_F_ | PER_JOB_FAMILY_SUB_FAMILIES_F |
| perjoblegf-3694.html | PER_JOB_LEG_F_ | PER_JOB_LEG_F |
| perjobseitcategory-32026.html | PER_JOBS_EIT_CATEGORY_ | PER_JOBS_EIT_CATEGORY |
| perjobsf-17125.html | PER_JOBS_F_ | PER_JOBS_F |
| perjobsftl-6799.html | PER_JOBS_F_TL_ | PER_JOBS_F_TL |
| perldgsecurityprofileldgs-18895.html | PER_LDG_SECURITY_PROFILE_LDGS_ | PER_LDG_SECURITY_PROFILE_LDGS |
| perldgsecurityprofiles-22802.html | PER_LDG_SECURITY_PROFILES_ | PER_LDG_SECURITY_PROFILES |
| perlocaddressusagesf-13898.html | PER_LOC_ADDRESS_USAGES_F_ | PER_LOC_ADDRESS_USAGES_F |
| perlocationdetailsf-21547.html | PER_LOCATION_DETAILS_F_ | PER_LOCATION_DETAILS_F |
| perlocationdetailsftl-8420.html | PER_LOCATION_DETAILS_F_TL_ | PER_LOCATION_DETAILS_F_TL |
| perlocationextrainfof-28800.html | PER_LOCATION_EXTRA_INFO_F_ | PER_LOCATION_EXTRA_INFO_F |
| perlocationlegf-15894.html | PER_LOCATION_LEG_F_ | PER_LOCATION_LEG_F |
| perlocations-11710.html | PER_LOCATIONS_ | PER_LOCATIONS |
| perlocationsecurityprofile-29070.html | PER_LOCATION_SECURITY_PROFILE_ | PER_LOCATION_SECURITY_PROFILES |
| perloceitcategory-20961.html | PER_LOC_EIT_CATEGORY_ | PER_LOC_EIT_CATEGORY |
| perlocsecprofilelocations-7038.html | PER_LOC_SEC_PROFILE_LOCATIONS_ | PER_LOC_SEC_PROFILE_LOCATIONS |
| pernationalidentifiers-12278.html | PER_NATIONAL_IDENTIFIERS_ | PER_NATIONAL_IDENTIFIERS |
| perorgsecprofileclasses-24660.html | PER_ORG_SEC_PROFILE_CLASSES_ | PER_ORG_SEC_PROFILE_CLASSES |
| perorgsecprofileorgs-9433.html | PER_ORG_SEC_PROFILE_ORGS_ | PER_ORG_SEC_PROFILE_ORGS |
| perorgsecurityprofiles-15592.html | PER_ORG_SECURITY_PROFILES_ | PER_ORG_SECURITY_PROFILES |
| perpassports-28595.html | PER_PASSPORTS_ | PER_PASSPORTS |
| perpeopleextrainfof-12839.html | PER_PEOPLE_EXTRA_INFO_F_ | PER_PEOPLE_EXTRA_INFO_F |
| perpeoplegroups-7562.html | PER_PEOPLE_GROUPS_ | PER_PEOPLE_GROUPS |
| perpeoplelegislativef-6184.html | PER_PEOPLE_LEGISLATIVE_F_ | PER_PEOPLE_LEGISLATIVE_F |
| perperiodsofservice-26707.html | PER_PERIODS_OF_SERVICE_ | PER_PERIODS_OF_SERVICE |
| perpersonaddrusagesf-26647.html | PER_PERSON_ADDR_USAGES_F_ | PER_PERSON_ADDR_USAGES_F |
| perpersondlvrymethods-20482.html | PER_PERSON_DLVRY_METHODS_ | PER_PERSON_DLVRY_METHODS |
| perpersonnamesf-30341.html | PER_PERSON_NAMES_F_ | PER_PERSON_NAMES_F |
| perpersons-15194.html | PER_PERSONS_ | PER_PERSONS |
| perpersonsecprofmgrtypes-18687.html | PER_PERSON_SEC_PROF_MGR_TYPES_ | PER_PERSON_SEC_PROF_MGR_TYPES |
| perpersonsecprofpertypes-29800.html | PER_PERSON_SEC_PROF_PER_TYPES_ | PER_PERSON_SEC_PROF_PER_TYPES |
| perpersonsecurityprofiles-22974.html | PER_PERSON_SECURITY_PROFILES_ | PER_PERSON_SECURITY_PROFILES |
| perpersontypeusagesm-4480.html | PER_PERSON_TYPE_USAGES_M_ | PER_PERSON_TYPE_USAGES_M |
| perphones-7869.html | PER_PHONES_ | PER_PHONES |
| perposeitcategory-29316.html | PER_POS_EIT_CATEGORY_ | PER_POS_EIT_CATEGORY |
| perposfundingpositionsf-30612.html | PER_POS_FUNDING_POSITIONS_F_ | PER_POS_FUNDING_POSITIONS_F |
| perpositionbudgets-6295.html | PER_POSITION_BUDGETS_ | PER_POSITION_BUDGETS |
| perpositionbudgetstl-22850.html | PER_POSITION_BUDGETS_TL_ | PER_POSITION_BUDGETS_TL |
| perpositionextrainfof-24699.html | PER_POSITION_EXTRA_INFO_F_ | PER_POSITION_EXTRA_INFO_F |
| perpositionhierarchyf-29521.html | PER_POSITION_HIERARCHY_F_ | PER_POSITION_HIERARCHY_F |
| perpositionlegf-26690.html | PER_POSITION_LEG_F_ | PER_POSITION_LEG_F |
| perpositionsecurityprofile-14093.html | PER_POSITION_SECURITY_PROFILE_ | PER_POSITION_SECURITY_PROFILES |
| perpossecprfaorscope-22565.html | PER_POS_SECPRF_AORSCOPE_ | PER_POS_SECPRF_AORSCOPE |
| perpossecprofilepositions-24683.html | PER_POS_SEC_PROFILE_POSITIONS_ | PER_POS_SEC_PROFILE_POSITIONS |
| perprsnsecprofaorscopes-17815.html | PER_PRSN_SEC_PROF_AOR_SCOPES_ | PER_PRSN_SEC_PROF_AOR_SCOPES |
| perprsnsecprofexclusions-12211.html | PER_PRSN_SEC_PROF_EXCLUSIONS_ | PER_PRSN_SEC_PROF_EXCLUSIONS |
| perpublicprsnsecprofasgs-13844.html | PER_PUBLIC_PRSN_SEC_PROF_ASGS_ | PER_PUBLIC_PRSN_SEC_PROF_ASGS |
| perpublicprsnsecprofdtls-27375.html | PER_PUBLIC_PRSN_SEC_PROF_DTLS_ | PER_PUBLIC_PRSN_SEC_PROF_DTLS |
| perpublicprsnsecprofiles-16971.html | PER_PUBLIC_PRSN_SEC_PROFILES_ | PER_PUBLIC_PRSN_SEC_PROFILES |
| perratesf-21360.html | PER_RATES_F_ | PER_RATES_F |
| perratesftl-18988.html | PER_RATES_F_TL_ | PER_RATES_F_TL |
| perratevaluesf-15750.html | PER_RATE_VALUES_F_ | PER_RATE_VALUES_F |
| perreligions-11775.html | PER_RELIGIONS_ | PER_RELIGIONS |
| perrolemappingroles-32340.html | PER_ROLE_MAPPING_ROLES_ | PER_ROLE_MAPPING_ROLES |
| perrolemappings-27983.html | PER_ROLE_MAPPINGS_ | PER_ROLE_MAPPINGS |
| perscheduleassignments-14471.html | PER_SCHEDULE_ASSIGNMENTS_ | PER_SCHEDULE_ASSIGNMENTS |
| perscheduleexceptions-5102.html | PER_SCHEDULE_EXCEPTIONS_ | PER_SCHEDULE_EXCEPTIONS |
| persearchfiltermappings-15091.html | PER_SEARCH_FILTER_MAPPINGS_ | PER_SEARCH_FILTER_MAPPINGS |
| persearchfilters-31936.html | PER_SEARCH_FILTERS_ | PER_SEARCH_FILTERS |
| persenioritydates-9528.html | PER_SENIORITY_DATES_ | PER_SENIORITY_DATES |
| persenioritydatesf-14647.html | PER_SENIORITY_DATES_F_ | PER_SENIORITY_DATES_F |
| persenioritydatessetup-15849.html | PER_SENIORITY_DATES_SETUP_ | PER_SENIORITY_DATES_SETUP |
| perseniorityhours-24403.html | PER_SENIORITY_HOURS_ | PER_SENIORITY_HOURS |
| pertasknotifications-11540.html | PER_TASK_NOTIFICATIONS_ | PER_TASK_NOTIFICATIONS |
| pertasksinchecklistb-17699.html | PER_TASKS_IN_CHECKLIST_B_ | PER_TASKS_IN_CHECKLIST_B |
| pertasksinchecklisttl-11498.html | PER_TASKS_IN_CHECKLIST_TL_ | PER_TASKS_IN_CHECKLIST_TL |
| pervalidgradesf-32326.html | PER_VALID_GRADES_F_ | PER_VALID_GRADES_F |
| pervisaspermitsf-29325.html | PER_VISAS_PERMITS_F_ | PER_VISAS_PERMITS_F |
| perworkinghourpatternsf-27607.html | PER_WORKING_HOUR_PATTERNS_F_ | PER_WORKING_HOUR_PATTERNS_F |

#### Notes

- 198 Foreign Keys row(s) name a table that has no page (or only an audit page): kept in fusion_keys, no foreign_key edge
- 3,875 mentions_fk edge(s) from column comments ('Foreign key to <loaded object>')

### Checks

- PASS — integrity_check: ok
- PASS — method/zone on fact rows: 0 row(s) not parsed/public
- PASS — every fact row cites a section: 0 row(s) with an unknown section_id
- PASS — every column row has its table: 0 orphan column row(s)
- PASS — node ids unique: 0 duplicate node id(s)
- PASS — stored edges join nodes: 0 edge(s) with a missing end
- PASS — every section has text: 0 section(s) without text
- PASS — area on every section and fact row: no NULL area
- PASS — size: 36,257,792 bytes (limit 45,000,000)
- PASS — every page accounted for: 5,719 of 5,719
- PASS — no failed pages: 0 failure(s)

## public-guides.db

- Status: **ok**
- Database: `knowledge/public/index/public-guides.db` (22,372,352 bytes, limit 45,000,000)
- AI queue: 273 jobs (section-split 264, section-start 9) in `knowledge/public/work/ai-queue.jsonl`

### Pages per PDF

| Source | Document | File | In sections | Blank | Queued | Total | pdfinfo | Sections | HDL lines | Heading not found |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P2 | p2-fahdl | hcm-data-loader.pdf | 230 | 14 | 0 | 244 | 244 | 196 | 162 | 0 |
| P3 | p3-fahbo | hcm-data-loading-business-objects.pdf | 1,217 | 29 | 0 | 1,246 | 1,246 | 903 | 4,510 | 1 |
| P4 | p4-faigh | implementing-global-human-resources.pdf | 420 | 0 | 0 | 420 | 420 | 359 | 0 | 0 |
| P5 | p5-e59055 | e59055.pdf | 953 | 9 | 0 | 962 | 962 | 508 | 0 | 2 |
| P5 | p5-e59056 | e59056.pdf | 693 | 5 | 0 | 698 | 698 | 268 | 0 | 1 |
| P5 | p5-e59057 | e59057.pdf | 483 | 9 | 0 | 492 | 492 | 267 | 0 | 1 |
| P5 | p5-e59058 | e59058.pdf | 411 | 5 | 0 | 416 | 416 | 84 | 0 | 1 |
| P5 | p5-e59059 | e59059.pdf | 728 | 10 | 0 | 738 | 738 | 283 | 0 | 1 |
| P5 | p5-e59060 | e59060.pdf | 246 | 8 | 0 | 254 | 254 | 146 | 0 | 1 |
| P5 | p5-e59061 | e59061.pdf | 0 | 0 | 264 | 264 | 264 | 4 | 0 | 0 |
| P5 | p5-e59062 | e59062.pdf | 468 | 10 | 0 | 478 | 478 | 224 | 0 | 1 |
| P6 | p6-e20378 | e20378.pdf | 210 | 14 | 0 | 224 | 224 | 139 | 0 | 0 |
| P7 | p7-fahex | hcm-extracts.pdf | 140 | 6 | 0 | 146 | 146 | 133 | 0 | 0 |
| **all** | | | **6,199** | **119** | **264** | **6,582** | **6,582** | | | |

Each physical page is counted once: queued (whole page sent to the AI queue), else blank (no text once running headers and footers are dropped), else in sections. *Heading not found*: sections that start at the page top, each with a `section-start` job in the AI queue.

| Table | Rows |
|---|---:|
| documents | 13 |
| sections | 3,514 |
| hdl_examples | 4,672 |

### Documents

| Doc id | Title | Part number | Release |
|---|---|---|---|
| p2-fahdl | HCM Data Loader | G34704-05 | FA Latest |
| p3-fahbo | HCM Data Loading Business Objects | G34705-18 | FA Latest |
| p4-faigh | Implementing Global Human Resources | G34712-13 | FA Latest |
| p5-e59055 | Oracle HRMS Compensation and Benefits Management Guide | E59055-13 | 12.2 |
| p5-e59056 | Oracle HRMS Configuring, Reporting, and System Administration Guide | E59056-13 | 12.2 |
| p5-e59057 | Oracle HRMS Enterprise and Workforce Management Guide | E59057-16 | 12.2 |
| p5-e59058 | Oracle HRMS FastFormula User Guide | E59058-08 | 12.2 |
| p5-e59059 | Oracle HRMS Implementation Guide | E59059-24 | 12.2 |
| p5-e59060 | Oracle HRMS Payroll Processing Management Guide | E59060-18 | 12.2 |
| p5-e59061 | Oracle HRMS Window Navigation and Reports Guide | E59061-11 | 12.2 |
| p5-e59062 | Oracle HRMS Workforce Sourcing, Deployment, and Talent Management Guide | E59062-19 | 12.2 |
| p6-e20378 | Oracle Fusion Applications Coexistence for HCM Implementation Guide | E20378-05 | 11.1.7 |
| p7-fahex | HCM Extracts | G34706-06 | FA Latest |

### Failures (0)

None.

### Notes

- p5-e59061: every page queued (section-split): 4 bookmarks for 264 pages: split by window heading

### Checks

- PASS — integrity_check: ok
- PASS — method/zone on fact rows: 0 row(s) not parsed/public
- PASS — every fact row cites a section: 0 row(s) with an unknown section_id
- PASS — node ids unique: 0 duplicate node id(s)
- PASS — stored edges join nodes: 0 edge(s) with a missing end
- PASS — every section has text: 0 section(s) without text
- PASS — area on every section and fact row: no NULL area
- PASS — size: 22,372,352 bytes (limit 45,000,000)
- PASS — every page accounted for: 6,582 of 6,582 pages in 13 PDF(s)
- PASS — no failed PDFs: 0 failure(s)
