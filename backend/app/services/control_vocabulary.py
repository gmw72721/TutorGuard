"""Normalized adaptive-control vocabulary."""

BASE_CONTROL_KEYS = {
    "give_final_answer",
    "provide_full_solution",
    "use_exact_problem_numbers",
    "show_first_step",
    "show_intermediate_steps",
    "identify_specific_student_mistake",
    "check_student_work",
    "eliminate_wrong_answers",
    "reveal_correct_choice",
    "write_full_response",
    "generate_outline",
    "rewrite_student_work",
    "provide_analogy",
    "define_key_terms",
    "name_relevant_formula",
    "substitute_given_values",
    "explain_general_concept",
    "describe_strategy",
    "ask_student_to_continue",
}

PREFERRED_CONTROL_KEYS_BY_TYPE = {
    "algebra": {
        "use_exact_problem_numbers",
        "show_first_algebraic_transformation",
        "reveal_intermediate_simplified_equations",
        "identify_specific_student_mistake",
        "check_student_work",
        "give_final_answer",
    },
    "calculus": {
        "name_relevant_rule",
        "show_setup_without_computation",
        "perform_first_derivative_or_integral_step",
        "reveal_intermediate_symbolic_form",
        "check_student_work",
        "give_final_answer",
    },
    "statistics": {
        "identify_test_or_distribution",
        "define_hypotheses",
        "show_formula_with_variables",
        "substitute_given_values",
        "interpret_result",
        "give_final_answer",
    },
    "geometry_proof": {
        "name_relevant_theorems",
        "describe_proof_strategy",
        "reveal_next_proof_statement",
        "justify_missing_step",
        "show_nearly_complete_proof",
        "give_full_proof",
    },
    "essay": {
        "discuss_prompt_meaning",
        "suggest_thesis_direction",
        "generate_outline",
        "critique_student_draft",
        "rewrite_single_sentence",
        "write_full_response",
    },
    "multiple_choice": {
        "explain_general_concept",
        "identify_question_type",
        "eliminate_one_wrong_answer",
        "eliminate_wrong_answers",
        "compare_remaining_choices",
        "reveal_correct_choice",
    },
    "science_conceptual": {
        "define_key_terms",
        "explain_general_mechanism",
        "provide_analogy",
        "connect_concepts_to_question",
        "correct_specific_misconception",
        "give_final_explanation",
    },
}


def known_control_keys() -> set[str]:
    keys = set(BASE_CONTROL_KEYS)
    for question_type_keys in PREFERRED_CONTROL_KEYS_BY_TYPE.values():
        keys.update(question_type_keys)
    return keys
