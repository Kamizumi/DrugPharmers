import random
from .models import Drug
from .exam_rules import ANSWER_FORMATS, NAME_FIELDS, AnswerFormat, QuestionMode, IDENTIFY_PROMPT_FIELDS, GROUPING_FIELDS

def build_question(drug, question_mode, allowed_formats, prompt_field = None, answer_field = None):
    """Returns a question dict for this drug, including the correct answer"""
    if question_mode == QuestionMode.MIXED:
        question_mode = random.choice([QuestionMode.RECALL, QuestionMode.IDENTIFY])

    #----IDENTIFY: Show a fact (class, moa, etc.) -> Student picks the correct drug associated with it
    if question_mode == QuestionMode.IDENTIFY:
        prompt_candidates = [f for f in IDENTIFY_PROMPT_FIELDS if getattr(drug, f)]
        if prompt_field is None:
            prompt_field = random.choice(sorted(prompt_candidates))
        if answer_field is None:
            answer_field = random.choice(sorted(NAME_FIELDS))
        answer_format = AnswerFormat.MULTIPLE_CHOICE

        #Other drugs with a different prompt value; A whole table as a fallback
        tiers = [
            Drug.objects.exclude(**{prompt_field: getattr(drug, prompt_field)}),
            Drug.objects.exclude(pk = drug.pk),
        ]
        #Any of the drugs sharing the same prompt value is a correct answer, so these can't be a distractor
        disqualified = {getattr(d, answer_field) for d in Drug.objects.filter(**{prompt_field: getattr(drug, prompt_field)})}

    #----RECALL: Show the drug name, student gives us a fact about it
    else:
        if prompt_field is None:
            prompt_field = random.choice(sorted(NAME_FIELDS))
        answer_candidates = [f for f in ANSWER_FORMATS if f != prompt_field and getattr(drug, f)]
        if answer_field is None:
            answer_field = random.choice(answer_candidates)
        possible = ANSWER_FORMATS[answer_field]
        wanted = ({AnswerFormat.FREE_TEXT, AnswerFormat.MULTIPLE_CHOICE} 
                  if allowed_formats == AnswerFormat.BOTH else {allowed_formats})
        answer_format = random.choice(sorted(possible & wanted or possible))

        #Never pull from the drug's own pharm class: Siblings have reworded but equivalent answers
        #That results in 2 correct choices; Grouping fields (same thing as class labels)
        #are shared by many drugs, so exclude everyone that has a same label
        base = Drug.objects.exclude(pharm_class = drug.pharm_class)
        if answer_field in GROUPING_FIELDS:
            base = base.exclude(**{answer_field : getattr(drug, answer_field)})

        #Closest first: same drug class -> same body system -> anything else
        tiers = [
            base.filter(drug_class = drug.drug_class),
            base.filter(therapeutic_category = drug.therapeutic_category),
            base,
        ]

        #Matches on value, not its row. An unrelated drug can carry identical text
        disqualified = {getattr(s, answer_field) for s in Drug.objects.filter(pharm_class = drug.pharm_class)}

    correct = getattr(drug, answer_field)

    #----MULTIPLE CHOICE: Fill from the closest tier until there are enough options
    if answer_format == AnswerFormat.MULTIPLE_CHOICE:
        pool = set()
        for tier in tiers:
            pool |= {getattr(d, answer_field) for d in tier if getattr(d, answer_field)} - disqualified

            #6 so there's room for answers (specifically wrong ones); helps reduce amount of repeats
            if len(pool) >= 6:
                break

        choices = random.sample(sorted(pool), 3 ) + [correct]
        random.shuffle(choices)

        assert len(choices) == 4
        assert choices.count(correct) == 1
    else:
        choices = None

    return {
        "drug_id" : drug.pk,
        "prompt_field" : prompt_field,
        "prompt_value" : getattr(drug, prompt_field),
        "answer_field" : answer_field,
        "answer_format" : answer_format,
        "correct_answer" : correct,
        "choices" : choices
    }

def generate_questions(drugs, question_mode, allowed_formats):
    """A drug queryset filtered from the ranking range"""
    return [build_question(d, question_mode, allowed_formats) for d in drugs]