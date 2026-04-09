"""Study service — CRUD operations on the USDM graph model in Neo4j."""

from datetime import datetime, timezone
from uuid import uuid4

from loguru import logger

from app.core.database import Neo4jConnection
from app.core.exceptions import StudyNotFoundError
from app.models.study import (
    StudyInput,
    StudySummary,
    StudyDetail,
)


class StudyService:
    """Manages study data as a USDM-aligned graph in Neo4j."""

    # ── Create ────────────────────────────────────────────────────────────

    def create_study(self, study_input: StudyInput, created_by: str = "") -> str:
        """Persist a complete study as a connected graph. Returns the study ID."""
        study_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()

        with Neo4jConnection.get_session() as session:
            session.execute_write(
                self._tx_create_study_graph, study_id, now, study_input, created_by
            )

        logger.info(f"Study created: {study_id} by {created_by}")
        return study_id

    @staticmethod
    def _tx_create_study_graph(tx, study_id: str, created_at: str, si: StudyInput, created_by: str = ""):
        ident = si.identification
        # ── Study node ────────────────────────────────────────────────
        tx.run(
            """
            CREATE (s:Study {
                id: $id,
                title: $title,
                short_title: $short_title,
                protocol_id: $protocol_id,
                version: $version,
                version_date: $version_date,
                sponsor: $sponsor,
                phase: $phase,
                study_type: $study_type,
                therapeutic_area: $therapeutic_area,
                indication: $indication,
                status: 'Draft',
                created_at: $created_at,
                created_by: $created_by
            })
            """,
            id=study_id,
            title=ident.title,
            short_title=ident.short_title or "",
            protocol_id=ident.protocol_id,
            version=ident.version,
            version_date=str(ident.version_date),
            sponsor=ident.sponsor,
            phase=ident.phase.value,
            study_type=ident.study_type.value,
            therapeutic_area=ident.therapeutic_area,
            indication=ident.indication,
            created_at=created_at,
            created_by=created_by,
        )

        # ── Rationale node ────────────────────────────────────────────
        rat = si.rationale
        tx.run(
            """
            MATCH (s:Study {id: $study_id})
            CREATE (r:Rationale {
                id: $id,
                disease_background: $disease_background,
                current_treatment: $current_treatment,
                unmet_need: $unmet_need,
                mechanism_of_action: $mechanism_of_action,
                prior_studies_summary: $prior_studies_summary,
                study_rationale: $study_rationale
            })
            CREATE (s)-[:HAS_RATIONALE]->(r)
            """,
            study_id=study_id,
            id=str(uuid4()),
            disease_background=rat.disease_background,
            current_treatment=rat.current_treatment or "",
            unmet_need=rat.unmet_need or "",
            mechanism_of_action=rat.mechanism_of_action,
            prior_studies_summary=rat.prior_studies_summary or "",
            study_rationale=rat.study_rationale,
        )

        # ── Study Design node ────────────────────────────────────────
        des = si.design
        design_id = str(uuid4())
        tx.run(
            """
            MATCH (s:Study {id: $study_id})
            CREATE (d:StudyDesign {
                id: $id,
                randomization: $randomization,
                blinding: $blinding,
                allocation_ratio: $allocation_ratio,
                number_of_arms: $number_of_arms,
                study_duration: $study_duration,
                duration_unit: $duration_unit,
                treatment_duration: $treatment_duration,
                treatment_duration_unit: $treatment_duration_unit,
                follow_up_duration: $follow_up_duration,
                follow_up_duration_unit: $follow_up_duration_unit,
                adaptive_design: $adaptive_design,
                adaptive_design_details: $adaptive_design_details
            })
            CREATE (s)-[:HAS_DESIGN]->(d)
            """,
            study_id=study_id,
            id=design_id,
            randomization=des.randomization.value,
            blinding=des.blinding.value,
            allocation_ratio=des.allocation_ratio.value if des.allocation_ratio else "",
            number_of_arms=des.number_of_arms,
            study_duration=des.study_duration,
            duration_unit=des.duration_unit.value,
            treatment_duration=des.treatment_duration or 0,
            treatment_duration_unit=des.treatment_duration_unit.value if des.treatment_duration_unit else "",
            follow_up_duration=des.follow_up_duration or 0,
            follow_up_duration_unit=des.follow_up_duration_unit.value if des.follow_up_duration_unit else "",
            adaptive_design=des.adaptive_design,
            adaptive_design_details=des.adaptive_design_details or "",
        )

        # ── Study Arms ───────────────────────────────────────────────
        for arm in des.arms:
            tx.run(
                """
                MATCH (d:StudyDesign {id: $design_id})
                CREATE (a:StudyArm {
                    id: $id, name: $name, type: $type,
                    description: $description, size: $size
                })
                CREATE (d)-[:HAS_ARM]->(a)
                """,
                design_id=design_id,
                id=str(uuid4()),
                name=arm.name,
                type=arm.type.value,
                description=arm.description,
                size=arm.size or 0,
            )

        # ── Objectives ───────────────────────────────────────────────
        for obj in si.objectives_and_endpoints.objectives:
            tx.run(
                """
                MATCH (s:Study {id: $study_id})
                CREATE (o:StudyObjective {
                    id: $id, type: $type, description: $description
                })
                CREATE (s)-[:HAS_OBJECTIVE]->(o)
                """,
                study_id=study_id,
                id=str(uuid4()),
                type=obj.type.value,
                description=obj.description,
            )

        # ── Endpoints ────────────────────────────────────────────────
        for ep in si.objectives_and_endpoints.endpoints:
            tx.run(
                """
                MATCH (s:Study {id: $study_id})
                CREATE (e:StudyEndpoint {
                    id: $id, type: $type, description: $description,
                    measurement: $measurement, timepoint: $timepoint
                })
                CREATE (s)-[:HAS_ENDPOINT]->(e)
                """,
                study_id=study_id,
                id=str(uuid4()),
                type=ep.type.value,
                description=ep.description,
                measurement=ep.measurement or "",
                timepoint=ep.timepoint or "",
            )

        # ── Population ───────────────────────────────────────────────
        pop = si.population
        pop_id = str(uuid4())
        tx.run(
            """
            MATCH (s:Study {id: $study_id})
            CREATE (p:StudyPopulation {
                id: $id,
                target_population_description: $desc,
                min_age: $min_age,
                max_age: $max_age,
                sex: $sex,
                target_sample_size: $sample_size
            })
            CREATE (s)-[:HAS_POPULATION]->(p)
            """,
            study_id=study_id,
            id=pop_id,
            desc=pop.target_population_description,
            min_age=pop.min_age or 0,
            max_age=pop.max_age or 120,
            sex=pop.sex,
            sample_size=pop.target_sample_size,
        )

        # ── Eligibility Criteria ─────────────────────────────────────
        for crit in pop.criteria:
            tx.run(
                """
                MATCH (p:StudyPopulation {id: $pop_id})
                CREATE (c:EligibilityCriterion {
                    id: $id, type: $type,
                    description: $description, category: $category
                })
                CREATE (p)-[:HAS_CRITERION]->(c)
                """,
                pop_id=pop_id,
                id=str(uuid4()),
                type=crit.type.value,
                description=crit.description,
                category=crit.category or "",
            )

        # ── Interventions ────────────────────────────────────────────
        for intv in si.interventions:
            tx.run(
                """
                MATCH (s:Study {id: $study_id})
                CREATE (i:StudyIntervention {
                    id: $id, name: $name, type: $type,
                    description: $description, dose: $dose,
                    route: $route, frequency: $frequency,
                    duration: $duration
                })
                CREATE (s)-[:HAS_INTERVENTION]->(i)
                """,
                study_id=study_id,
                id=str(uuid4()),
                name=intv.name,
                type=intv.type.value,
                description=intv.description or "",
                dose=intv.dose or "",
                route=intv.route.value if intv.route else "",
                frequency=intv.frequency or "",
                duration=intv.duration or "",
            )

        # ── Statistical Considerations ───────────────────────────────
        stat = si.statistical_considerations
        tx.run(
            """
            MATCH (s:Study {id: $study_id})
            CREATE (st:StatisticalPlan {
                id: $id,
                sample_size_justification: $ssj,
                primary_analysis_method: $pam,
                significance_level: $sig,
                power: $power,
                interim_analysis: $interim,
                interim_analysis_details: $interim_details,
                missing_data_handling: $missing
            })
            CREATE (s)-[:HAS_STATISTICAL_PLAN]->(st)
            """,
            study_id=study_id,
            id=str(uuid4()),
            ssj=stat.sample_size_justification,
            pam=stat.primary_analysis_method,
            sig=stat.significance_level,
            power=stat.power,
            interim=stat.interim_analysis,
            interim_details=stat.interim_analysis_details or "",
            missing=stat.missing_data_handling or "",
        )

        # ── Safety ───────────────────────────────────────────────────
        safe = si.safety
        tx.run(
            """
            MATCH (s:Study {id: $study_id})
            CREATE (sf:SafetyPlan {
                id: $id,
                adverse_event_reporting: $aer,
                serious_adverse_event_process: $sae,
                data_safety_monitoring_board: $dsmb,
                dsmb_details: $dsmb_details,
                stopping_rules: $stopping
            })
            CREATE (s)-[:HAS_SAFETY_PLAN]->(sf)
            """,
            study_id=study_id,
            id=str(uuid4()),
            aer=safe.adverse_event_reporting,
            sae=safe.serious_adverse_event_process or "",
            dsmb=safe.data_safety_monitoring_board,
            dsmb_details=safe.dsmb_details or "",
            stopping=safe.stopping_rules or "",
        )

        # ── StudyProtocolVersion (USDM) ─────────────────────────────
        tx.run(
            """
            MATCH (s:Study {id: $study_id})
            CREATE (v:StudyProtocolVersion {
                id: $id,
                version_number: $version,
                version_date: $version_date,
                status: 'Draft'
            })
            CREATE (s)-[:HAS_VERSION]->(v)
            """,
            study_id=study_id,
            id=str(uuid4()),
            version=ident.version,
            version_date=str(ident.version_date),
        )

        # ── StudyEpochs, Encounters & Activities (USDM) ─────────────
        for epoch in des.epochs:
            epoch_id = str(uuid4())
            tx.run(
                """
                MATCH (d:StudyDesign {id: $design_id})
                CREATE (ep:StudyEpoch {
                    id: $id, name: $name, type: $type,
                    sequence_order: $order,
                    duration: $duration, duration_unit: $duration_unit,
                    description: $description
                })
                CREATE (d)-[:HAS_EPOCH]->(ep)
                """,
                design_id=design_id,
                id=epoch_id,
                name=epoch.name,
                type=epoch.type.value,
                order=epoch.order,
                duration=epoch.duration or 0,
                duration_unit=epoch.duration_unit.value if epoch.duration_unit else "",
                description=epoch.description or "",
            )
            for enc in epoch.encounters:
                enc_id = str(uuid4())
                tx.run(
                    """
                    MATCH (ep:StudyEpoch {id: $epoch_id})
                    CREATE (en:Encounter {
                        id: $id, name: $name,
                        description: $description,
                        visit_window: $visit_window
                    })
                    CREATE (ep)-[:HAS_ENCOUNTER]->(en)
                    """,
                    epoch_id=epoch_id,
                    id=enc_id,
                    name=enc.name,
                    description=enc.description or "",
                    visit_window=enc.visit_window or "",
                )
                for act in enc.activities:
                    tx.run(
                        """
                        MATCH (en:Encounter {id: $enc_id})
                        CREATE (a:Activity {
                            id: $id, name: $name, type: $type,
                            description: $description,
                            is_conditional: $is_conditional
                        })
                        CREATE (en)-[:HAS_ACTIVITY]->(a)
                        """,
                        enc_id=enc_id,
                        id=str(uuid4()),
                        name=act.name,
                        type=act.type.value,
                        description=act.description or "",
                        is_conditional=act.is_conditional,
                    )

        # ── StudyCells (Arm × Epoch matrix) ──────────────────────────
        for cell in des.study_cells:
            tx.run(
                """
                MATCH (d:StudyDesign {id: $design_id})
                OPTIONAL MATCH (d)-[:HAS_ARM]->(a:StudyArm {name: $arm_name})
                OPTIONAL MATCH (d)-[:HAS_EPOCH]->(ep:StudyEpoch {name: $epoch_name})
                CREATE (c:StudyCell {
                    id: $id, arm_name: $arm_name, epoch_name: $epoch_name,
                    description: $description
                })
                CREATE (d)-[:HAS_CELL]->(c)
                FOREACH (_ IN CASE WHEN a IS NOT NULL THEN [1] ELSE [] END |
                    CREATE (c)-[:BELONGS_TO_ARM]->(a))
                FOREACH (_ IN CASE WHEN ep IS NOT NULL THEN [1] ELSE [] END |
                    CREATE (c)-[:BELONGS_TO_EPOCH]->(ep))
                """,
                design_id=design_id,
                id=str(uuid4()),
                arm_name=cell.arm_name,
                epoch_name=cell.epoch_name,
                description=cell.description or "",
            )

    # ── Read ──────────────────────────────────────────────────────────────

    def get_study(self, study_id: str) -> dict:
        """Retrieve full study graph as a nested dictionary."""
        with Neo4jConnection.get_session() as session:
            result = session.execute_read(self._tx_get_study, study_id)
        if result is None:
            raise StudyNotFoundError(study_id)
        return result

    @staticmethod
    def _tx_get_study(tx, study_id: str) -> dict | None:
        # Study node
        rec = tx.run("MATCH (s:Study {id: $id}) RETURN s", id=study_id).single()
        if rec is None:
            return None
        study = dict(rec["s"])

        # Rationale
        rat = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_RATIONALE]->(r:Rationale) RETURN r",
            id=study_id,
        ).single()
        study["rationale"] = dict(rat["r"]) if rat else {}

        # Design
        des = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_DESIGN]->(d:StudyDesign) RETURN d",
            id=study_id,
        ).single()
        study["design"] = dict(des["d"]) if des else {}

        # Arms
        arms_result = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_DESIGN]->(d)-[:HAS_ARM]->(a:StudyArm) RETURN a",
            id=study_id,
        )
        study["arms"] = [dict(r["a"]) for r in arms_result]

        # Objectives
        objs = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_OBJECTIVE]->(o:StudyObjective) RETURN o",
            id=study_id,
        )
        study["objectives"] = [dict(r["o"]) for r in objs]

        # Endpoints
        eps = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_ENDPOINT]->(e:StudyEndpoint) RETURN e",
            id=study_id,
        )
        study["endpoints"] = [dict(r["e"]) for r in eps]

        # Population
        pop = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_POPULATION]->(p:StudyPopulation) RETURN p",
            id=study_id,
        ).single()
        study["population"] = dict(pop["p"]) if pop else {}

        # Criteria
        crits = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_POPULATION]->(p)-[:HAS_CRITERION]->(c:EligibilityCriterion) RETURN c",
            id=study_id,
        )
        study["criteria"] = [dict(r["c"]) for r in crits]

        # Interventions
        intvs = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_INTERVENTION]->(i:StudyIntervention) RETURN i",
            id=study_id,
        )
        study["interventions"] = [dict(r["i"]) for r in intvs]

        # Statistical Plan
        stat = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_STATISTICAL_PLAN]->(st:StatisticalPlan) RETURN st",
            id=study_id,
        ).single()
        study["statistical_plan"] = dict(stat["st"]) if stat else {}

        # Safety Plan
        safe = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_SAFETY_PLAN]->(sf:SafetyPlan) RETURN sf",
            id=study_id,
        ).single()
        study["safety_plan"] = dict(safe["sf"]) if safe else {}

        # StudyProtocolVersion (USDM)
        ver = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_VERSION]->(v:StudyProtocolVersion) RETURN v",
            id=study_id,
        ).single()
        study["protocol_version"] = dict(ver["v"]) if ver else {}

        # StudyEpochs with Encounters and Activities (USDM)
        epoch_records = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_DESIGN]->(d)-[:HAS_EPOCH]->(ep:StudyEpoch) "
            "RETURN ep ORDER BY ep.sequence_order",
            id=study_id,
        )
        epochs = []
        for er in epoch_records:
            epoch = dict(er["ep"])
            # Encounters in this epoch
            enc_records = tx.run(
                "MATCH (ep:StudyEpoch {id: $eid})-[:HAS_ENCOUNTER]->(en:Encounter) RETURN en",
                eid=epoch["id"],
            )
            encounters = []
            for enr in enc_records:
                encounter = dict(enr["en"])
                # Activities in this encounter
                act_records = tx.run(
                    "MATCH (en:Encounter {id: $enid})-[:HAS_ACTIVITY]->(a:Activity) RETURN a",
                    enid=encounter["id"],
                )
                encounter["activities"] = [dict(ar["a"]) for ar in act_records]
                encounters.append(encounter)
            epoch["encounters"] = encounters
            epochs.append(epoch)
        study["epochs"] = epochs

        # StudyCells (USDM)
        cells = tx.run(
            "MATCH (s:Study {id: $id})-[:HAS_DESIGN]->(d)-[:HAS_CELL]->(c:StudyCell) RETURN c",
            id=study_id,
        )
        study["study_cells"] = [dict(r["c"]) for r in cells]

        return study

    def list_studies(self, skip: int = 0, limit: int = 50) -> list[StudySummary]:
        """List all studies with summary information and pagination."""
        with Neo4jConnection.get_session() as session:
            result = session.execute_read(self._tx_list_studies, skip, limit)
        return result

    @staticmethod
    def _tx_list_studies(tx, skip: int = 0, limit: int = 50) -> list[StudySummary]:
        records = tx.run(
            "MATCH (s:Study) RETURN s ORDER BY s.created_at DESC SKIP $skip LIMIT $limit",
            skip=skip, limit=limit,
        )
        return [
            StudySummary(
                id=r["s"]["id"],
                title=r["s"]["title"],
                protocol_id=r["s"]["protocol_id"],
                phase=r["s"]["phase"],
                sponsor=r["s"]["sponsor"],
                status=r["s"]["status"],
                created_at=r["s"]["created_at"],
            )
            for r in records
        ]

    # ── Delete ────────────────────────────────────────────────────────────

    def delete_study(self, study_id: str) -> bool:
        """Delete a study and all its connected nodes."""
        with Neo4jConnection.get_session() as session:
            result = session.execute_write(self._tx_delete_study, study_id)
        return result

    @staticmethod
    def _tx_delete_study(tx, study_id: str) -> bool:
        result = tx.run(
            """
            MATCH (s:Study {id: $id})
            OPTIONAL MATCH (s)-[*]->(n)
            DETACH DELETE s, n
            RETURN count(s) AS deleted
            """,
            id=study_id,
        ).single()
        return result and result["deleted"] > 0
