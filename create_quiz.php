<?php
/**
 * Opprett ein quiz på kurset «Innføring i ASK» (id=3) med fem fleirvalsspørsmål.
 * Køyrer som CLI inni Moodle-containeren og brukar Moodle sine interne API-ar.
 */

define('CLI_SCRIPT', true);

require('/opt/bitnami/moodle/config.php');

$CFG->debug = E_ALL;
$CFG->debugdisplay = 1;
error_reporting(E_ALL);
ini_set('display_errors', '1');
require_once($CFG->dirroot . '/course/modlib.php');
require_once($CFG->dirroot . '/mod/quiz/lib.php');
require_once($CFG->dirroot . '/mod/quiz/locallib.php');
require_once($CFG->dirroot . '/question/engine/bank.php');
require_once($CFG->libdir . '/questionlib.php');

global $DB, $CFG, $USER;

$USER = $DB->get_record('user', ['username' => 'admin'], '*', MUST_EXIST);

$courseid = 3;
$sectionnum = 4;
$course = get_course($courseid);
$coursecontext = context_course::instance($courseid);

// 1. Sørg for at vi har ein spørsmålskategori for kurset
$category = question_make_default_categories([$coursecontext]);

// 2. Spørsmålsdata
$questions = [
    [
        'name' => 'Kva står ASK for?',
        'text' => '<p>Kva står forkortinga <strong>ASK</strong> for?</p>',
        'answers' => [
            ['Alternativ og Supplerande Kommunikasjon', 1.0],
            ['Automatisk Språk-Korrigering', 0.0],
            ['Audiovisuell Symbolsk Kommunikasjon', 0.0],
            ['Adaptiv Skriftleg Kommunikasjon', 0.0],
        ],
    ],
    [
        'name' => 'Alternativ vs supplerande',
        'text' => '<p>Eit døme på <em>alternativ</em> bruk av ASK er:</p>',
        'answers' => [
            ['Å støtte tale med teikn og gestar', 0.0],
            ['Å erstatte tale fullstendig med ei talemaskin', 1.0],
            ['Å bruke teiknspråk i tillegg til tale', 0.0],
            ['Å skrive notat for hand', 0.0],
        ],
    ],
    [
        'name' => 'Målgruppe',
        'text' => '<p>Kven kan ha nytte av ASK?</p>',
        'answers' => [
            ['Berre born med autisme', 0.0],
            ['Berre vaksne etter slag', 0.0],
            ['Personar i alle aldrar med ulike kommunikasjonsbehov', 1.0],
            ['Berre personar utan funksjonell tale', 0.0],
        ],
    ],
    [
        'name' => 'Modellering',
        'text' => '<p>Kva tyder <strong>modellering</strong> i ASK-samanheng?</p>',
        'answers' => [
            ['Å lage tredimensjonale modellar av talemaskiner', 0.0],
            ['At kommunikasjonspartnaren sjølv bruker ASK-symbol saman med tale', 1.0],
            ['Å trene ein maskinlæringsmodell på språkdata', 0.0],
            ['Ein type formell språkvurdering', 0.0],
        ],
    ],
    [
        'name' => 'Offisiell kjelde',
        'text' => '<p>Kor finn du offisielt fagstoff om ASK i Noreg?</p>',
        'answers' => [
            ['Wikipedia', 0.0],
            ['statped.no', 1.0],
            ['facebook.com', 0.0],
            ['YouTube', 0.0],
        ],
    ],
];

// 3. Opprett quiz-modulen i seksjon 4
$module = $DB->get_record('modules', ['name' => 'quiz'], '*', MUST_EXIST);

$moduleinfo = new stdClass();
$moduleinfo->course = $courseid;
$moduleinfo->module = $module->id;
$moduleinfo->modulename = 'quiz';
$moduleinfo->section = $sectionnum;
$moduleinfo->visible = 1;
$moduleinfo->visibleoncoursepage = 1;
$moduleinfo->cmidnumber = '';
$moduleinfo->groupmode = 0;
$moduleinfo->groupingid = 0;
$moduleinfo->availability = null;
$moduleinfo->completion = 1;
$moduleinfo->completionview = 0;
$moduleinfo->completionexpected = 0;

$moduleinfo->name = 'Sjekk forståinga – ASK';
$moduleinfo->intro = '<p>Fem korte spørsmål for å sjå om du har fått med deg det viktigaste. '
    . 'Du kan ta quizen så mange gonger du vil.</p>';
$moduleinfo->introformat = FORMAT_HTML;

// Quiz-spesifikke felt
$moduleinfo->timeopen = 0;
$moduleinfo->timeclose = 0;
$moduleinfo->timelimit = 0;
$moduleinfo->overduehandling = 'autosubmit';
$moduleinfo->graceperiod = 0;
$moduleinfo->preferredbehaviour = 'deferredfeedback';
$moduleinfo->canredoquestions = 0;
$moduleinfo->attempts = 0; // ubegrensa
$moduleinfo->attemptonlast = 0;
$moduleinfo->grademethod = 1; // høgste forsøk
$moduleinfo->decimalpoints = 2;
$moduleinfo->questiondecimalpoints = -1;
$moduleinfo->reviewattempt = 0x11110;
$moduleinfo->reviewcorrectness = 0x11110;
$moduleinfo->reviewmaxmarks = 0x11110;
$moduleinfo->reviewmarks = 0x11110;
$moduleinfo->reviewspecificfeedback = 0x11110;
$moduleinfo->reviewgeneralfeedback = 0x11110;
$moduleinfo->reviewrightanswer = 0x11110;
$moduleinfo->reviewoverallfeedback = 0x11110;
$moduleinfo->questionsperpage = 0;
$moduleinfo->navmethod = 'free';
$moduleinfo->shuffleanswers = 1;
$moduleinfo->sumgrades = 0;
$moduleinfo->grade = 10.0;
$moduleinfo->showuserpicture = 0;
$moduleinfo->showblocks = 0;
$moduleinfo->quizpassword = '';
$moduleinfo->password = '';
$moduleinfo->subnet = '';
$moduleinfo->browsersecurity = '-';
$moduleinfo->delay1 = 0;
$moduleinfo->delay2 = 0;

$moduleinfo = add_moduleinfo($moduleinfo, $course);
$quiz = $DB->get_record('quiz', ['id' => $moduleinfo->instance], '*', MUST_EXIST);
echo "Quiz oppretta: cmid={$moduleinfo->coursemodule}, quizid={$quiz->id}\n";

// 4. Lag spørsmåla og legg dei til i quizen
$qtype = question_bank::get_qtype('multichoice');

foreach ($questions as $idx => $qd) {
    $base = new stdClass();
    $base->id = 0;
    $base->category = $category->id;
    $base->qtype = 'multichoice';
    $base->createdby = $USER->id;
    $base->modifiedby = $USER->id;

    $form = new stdClass();
    $form->category = $category->id . ',' . $coursecontext->id;
    $form->name = $qd['name'];
    $form->questiontext = ['text' => $qd['text'], 'format' => FORMAT_HTML];
    $form->generalfeedback = ['text' => '', 'format' => FORMAT_HTML];
    $form->defaultmark = 1;
    $form->penalty = 0.3333333;
    $form->status = \core_question\local\bank\question_version_status::QUESTION_STATUS_READY;
    $form->idnumber = '';
    $form->qtype = 'multichoice';
    $form->single = 1;
    $form->shuffleanswers = 1;
    $form->answernumbering = 'abc';
    $form->showstandardinstruction = 0;
    $form->correctfeedback = ['text' => '<p>Riktig.</p>', 'format' => FORMAT_HTML];
    $form->partiallycorrectfeedback = ['text' => '<p>Delvis riktig.</p>', 'format' => FORMAT_HTML];
    $form->incorrectfeedback = ['text' => '<p>Feil – sjå seksjonane over.</p>', 'format' => FORMAT_HTML];
    $form->shownumcorrect = 0;

    $form->answer = [];
    $form->fraction = [];
    $form->feedback = [];
    foreach ($qd['answers'] as $i => $ans) {
        [$text, $frac] = $ans;
        $form->answer[$i] = ['text' => $text, 'format' => FORMAT_HTML];
        $form->fraction[$i] = $frac;
        $form->feedback[$i] = ['text' => '', 'format' => FORMAT_HTML];
    }

    $created = $qtype->save_question($base, $form);
    quiz_add_quiz_question($created->id, $quiz, 0);
    echo "  + spørsmål: {$qd['name']} (id={$created->id})\n";
}

// 5. Oppdater sumgrades
quiz_update_sumgrades($quiz);
echo "Ferdig.\n";
