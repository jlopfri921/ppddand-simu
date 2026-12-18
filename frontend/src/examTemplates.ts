// Synthetic examples from the portable exam contract. No official material.
export const examTemplates={
  "len": {
    "schema_version": 1,
    "code": "DEMO-LEN-01",
    "title": "Lengua Castellana · ejemplo de importación",
    "instructions": "Lea el estímulo y responda. Material sintético no oficial.",
    "duration_minutes": 15,
    "mode": "training",
    "result_scale": 100,
    "package": {
      "schema_version": 2,
      "subject_code": "LEN",
      "rights_confirmed": true,
      "stimuli": {},
      "rubrics": {
        "r1": {
          "title": "Justificación de la respuesta",
          "criteria": [
            {
              "title": "Precisión y explicación",
              "levels": [
                {
                  "label": "Insuficiente",
                  "descriptor": "No responde correctamente.",
                  "points": 0
                },
                {
                  "label": "Parcial",
                  "descriptor": "Respuesta parcialmente correcta o incompleta.",
                  "points": 1
                },
                {
                  "label": "Completa",
                  "descriptor": "Relaciona la ampliación horaria con las posibilidades de acceso de los estudiantes.",
                  "points": 2
                }
              ]
            }
          ]
        }
      },
      "questions": [
        {
          "question": {
            "title": "Interpretación",
            "prompt": "¿Qué medida favoreció el aumento de préstamos?",
            "stimulus": "La biblioteca amplió su horario dos tardes para facilitar el préstamo. El número de préstamos aumentó de 80 a 120 en un mes.",
            "type": "single_choice",
            "options": [
              "La ampliación del horario",
              "La reducción de libros",
              "El cierre de la biblioteca"
            ],
            "correct_index": 0,
            "points": 1,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Comprensión escrita",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "basic",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          }
        },
        {
          "question": {
            "title": "Justificación",
            "prompt": "Explica por qué la medida pudo mejorar el acceso a la lectura.",
            "stimulus": "La biblioteca amplió su horario dos tardes para facilitar el préstamo. El número de préstamos aumentó de 80 a 120 en un mes.",
            "type": "open_text",
            "points": 2,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Comprensión escrita",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "intermediate",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          },
          "rubric_key": "r1"
        }
      ]
    },
    "units": [
      {
        "title": "Biblioteca escolar",
        "question_positions": [
          0,
          1
        ]
      }
    ]
  },
  "mat": {
    "schema_version": 1,
    "code": "DEMO-MAT-01",
    "title": "Matemáticas · ejemplo de importación",
    "instructions": "Lea el estímulo y responda. Material sintético no oficial.",
    "duration_minutes": 15,
    "mode": "training",
    "result_scale": 100,
    "package": {
      "schema_version": 2,
      "subject_code": "MAT",
      "rights_confirmed": true,
      "stimuli": {},
      "rubrics": {
        "r1": {
          "title": "Justificación de la respuesta",
          "criteria": [
            {
              "title": "Precisión y explicación",
              "levels": [
                {
                  "label": "Insuficiente",
                  "descriptor": "No responde correctamente.",
                  "points": 0
                },
                {
                  "label": "Parcial",
                  "descriptor": "Respuesta parcialmente correcta o incompleta.",
                  "points": 1
                },
                {
                  "label": "Completa",
                  "descriptor": "25 %: (240−180)/240 × 100.",
                  "points": 2
                }
              ]
            }
          ]
        }
      },
      "questions": [
        {
          "question": {
            "title": "Interpretación",
            "prompt": "¿Cuántos litros menos consumió el martes?",
            "stimulus": "Un centro utilizó 240 litros de agua el lunes y 180 el martes.",
            "type": "single_choice",
            "options": [
              "60 litros",
              "420 litros",
              "20 litros"
            ],
            "correct_index": 0,
            "points": 1,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Resolución de problemas",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "basic",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          }
        },
        {
          "question": {
            "title": "Justificación",
            "prompt": "Calcula el porcentaje de reducción y explica el procedimiento.",
            "stimulus": "Un centro utilizó 240 litros de agua el lunes y 180 el martes.",
            "type": "open_text",
            "points": 2,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Resolución de problemas",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "intermediate",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          },
          "rubric_key": "r1"
        }
      ]
    },
    "units": [
      {
        "title": "Consumo de agua",
        "question_positions": [
          0,
          1
        ]
      }
    ]
  },
  "eng": {
    "schema_version": 1,
    "code": "DEMO-ENG-01",
    "title": "Inglés · ejemplo de importación",
    "instructions": "Lea el estímulo y responda. Material sintético no oficial.",
    "duration_minutes": 15,
    "mode": "training",
    "result_scale": 100,
    "package": {
      "schema_version": 2,
      "subject_code": "ENG",
      "rights_confirmed": true,
      "stimuli": {},
      "rubrics": {
        "r1": {
          "title": "Justificación de la respuesta",
          "criteria": [
            {
              "title": "Precisión y explicación",
              "levels": [
                {
                  "label": "Insuficiente",
                  "descriptor": "No responde correctamente.",
                  "points": 0
                },
                {
                  "label": "Parcial",
                  "descriptor": "Respuesta parcialmente correcta o incompleta.",
                  "points": 1
                },
                {
                  "label": "Completa",
                  "descriptor": "They bring seeds and share tools.",
                  "points": 2
                }
              ]
            }
          ]
        }
      },
      "questions": [
        {
          "question": {
            "title": "Interpretación",
            "prompt": "When does the garden open?",
            "stimulus": "Our school garden opens on Tuesday and Thursday. Students bring seeds and share tools.",
            "type": "single_choice",
            "options": [
              "Tuesday and Thursday",
              "Monday and Friday",
              "Every day"
            ],
            "correct_index": 0,
            "points": 1,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Comprensión escrita",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "basic",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          }
        },
        {
          "question": {
            "title": "Justificación",
            "prompt": "Explain how students work together in the garden.",
            "stimulus": "Our school garden opens on Tuesday and Thursday. Students bring seeds and share tools.",
            "type": "open_text",
            "points": 2,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Comprensión escrita",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "intermediate",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          },
          "rubric_key": "r1"
        }
      ]
    },
    "units": [
      {
        "title": "School garden",
        "question_positions": [
          0,
          1
        ]
      }
    ]
  },
  "fra": {
    "schema_version": 1,
    "code": "DEMO-FRA-01",
    "title": "Francés · ejemplo de importación",
    "instructions": "Lea el estímulo y responda. Material sintético no oficial.",
    "duration_minutes": 15,
    "mode": "training",
    "result_scale": 100,
    "package": {
      "schema_version": 2,
      "subject_code": "FRA",
      "rights_confirmed": true,
      "stimuli": {},
      "rubrics": {
        "r1": {
          "title": "Justificación de la respuesta",
          "criteria": [
            {
              "title": "Precisión y explicación",
              "levels": [
                {
                  "label": "Insuficiente",
                  "descriptor": "No responde correctamente.",
                  "points": 0
                },
                {
                  "label": "Parcial",
                  "descriptor": "Respuesta parcialmente correcta o incompleta.",
                  "points": 1
                },
                {
                  "label": "Completa",
                  "descriptor": "Ils apportent un livre et discutent ensemble.",
                  "points": 2
                }
              ]
            }
          ]
        }
      },
      "questions": [
        {
          "question": {
            "title": "Interpretación",
            "prompt": "Quand se réunit le club ?",
            "stimulus": "Le club de lecture se réunit le mercredi à seize heures. Les élèves apportent un livre et discutent ensemble.",
            "type": "single_choice",
            "options": [
              "Le mercredi",
              "Le lundi",
              "Le vendredi"
            ],
            "correct_index": 0,
            "points": 1,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Comprensión escrita",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "basic",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          }
        },
        {
          "question": {
            "title": "Justificación",
            "prompt": "Explique ce que font les élèves au club.",
            "stimulus": "Le club de lecture se réunit le mercredi à seize heures. Les élèves apportent un livre et discutent ensemble.",
            "type": "open_text",
            "points": 2,
            "curriculum": {
              "profile": "2.º ESO · ejemplo sintético",
              "skill": "Comprensión escrita",
              "mapping_basis": "teacher_estimate",
              "assessment_criteria": [
                "Interpretar información y justificar la respuesta"
              ],
              "cognitive_processes": [
                "Comprensión",
                "Aplicación"
              ]
            },
            "difficulty": "intermediate",
            "difficulty_basis": "teacher_estimate",
            "source_note": "Ejemplo sintético original no oficial"
          },
          "rubric_key": "r1"
        }
      ]
    },
    "units": [
      {
        "title": "Le club de lecture",
        "question_positions": [
          0,
          1
        ]
      }
    ]
  }
} as const;
