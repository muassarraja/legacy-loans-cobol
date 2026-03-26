       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOANPYMT.
      *================================================================*
      * LOANPYMT - Payment Schedule Generator                           *
      * For a given loan, iterates LOAN-TERM-MONTHS times computing     *
      * interest portion, principal portion, and remaining balance      *
      * for each payment period. Writes one output line per period.     *
      *================================================================*

       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT LOAN-FILE ASSIGN TO 'LOAN-MASTER.dat'
               ORGANIZATION IS LINE SEQUENTIAL
               FILE STATUS IS WS-LOAN-STATUS.
           SELECT SCHEDULE-FILE ASSIGN TO 'LOAN-OUTPUT.dat'
               ORGANIZATION IS LINE SEQUENTIAL
               FILE STATUS IS WS-SCHED-STATUS.

       DATA DIVISION.
       FILE SECTION.
       FD  LOAN-FILE.
       01  LOAN-FILE-RECORD            PIC X(94).

       FD  SCHEDULE-FILE.
       01  SCHEDULE-RECORD             PIC X(120).

       WORKING-STORAGE SECTION.
       01  WS-LOAN-STATUS              PIC XX.
       01  WS-SCHED-STATUS             PIC XX.

       01  WS-EOF-FLAG                 PIC X VALUE 'N'.
           88  WS-EOF                  VALUE 'Y'.

       COPY LOAN.CPY.

       01  WS-MONTHLY-RATE             PIC 9(3)V9(8).
       01  WS-PAYMENT-NUM              PIC 9(4).
       01  WS-INTEREST-PORTION         PIC S9(9)V99.
       01  WS-PRINCIPAL-PORTION        PIC S9(9)V99.
       01  WS-REMAINING-BALANCE        PIC S9(11)V99.

       01  WS-HEADER-LINE.
           05  FILLER                  PIC X(6) VALUE 'PERIOD'.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  FILLER                  PIC X(14) VALUE 'PAYMENT       '.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  FILLER                  PIC X(14) VALUE 'INTEREST      '.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  FILLER                  PIC X(14) VALUE 'PRINCIPAL     '.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  FILLER                  PIC X(14) VALUE 'BALANCE       '.

       01  WS-DETAIL-LINE.
           05  WS-DET-PERIOD           PIC Z,ZZ9.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  WS-DET-PAYMENT          PIC $$$,$$$,$$9.99.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  WS-DET-INTEREST         PIC $$$,$$$,$$9.99.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  WS-DET-PRINCIPAL        PIC $$$,$$$,$$9.99.
           05  FILLER                  PIC X(2) VALUE '  '.
           05  WS-DET-BALANCE          PIC $$$$,$$$,$$$,$$9.99.

       01  WS-LOAN-HEADER.
           05  FILLER                  PIC X(20)
               VALUE 'SCHEDULE FOR LOAN:  '.
           05  WS-HDR-LOAN-ID          PIC 9(12).
           05  FILLER                  PIC X(12)
               VALUE '  PRINCIPAL='.
           05  WS-HDR-PRINCIPAL        PIC $$$$,$$$,$$$,$$9.99.
           05  FILLER                  PIC X(7) VALUE '  RATE='.
           05  WS-HDR-RATE             PIC ZZ9.99.
           05  FILLER                  PIC X VALUE '%'.

       PROCEDURE DIVISION.
       0000-MAIN.
           PERFORM 0100-OPEN-FILES
           PERFORM 0200-READ-LOAN
           PERFORM UNTIL WS-EOF
               PERFORM 1000-GENERATE-SCHEDULE
               PERFORM 0200-READ-LOAN
           END-PERFORM
           PERFORM 0900-CLOSE-FILES
           STOP RUN.

       0100-OPEN-FILES.
           OPEN INPUT  LOAN-FILE
           OPEN OUTPUT SCHEDULE-FILE
           IF WS-LOAN-STATUS NOT = '00'
               DISPLAY 'ERROR OPENING LOAN FILE: ' WS-LOAN-STATUS
               STOP RUN
           END-IF.

       0200-READ-LOAN.
           READ LOAN-FILE INTO LOAN-RECORD
               AT END SET WS-EOF TO TRUE
           END-READ.

       0900-CLOSE-FILES.
           CLOSE LOAN-FILE
           CLOSE SCHEDULE-FILE.

       1000-GENERATE-SCHEDULE.
           MOVE LOAN-ID TO WS-HDR-LOAN-ID
           MOVE PRINCIPAL-AMOUNT TO WS-HDR-PRINCIPAL
           MOVE INTEREST-RATE TO WS-HDR-RATE
           WRITE SCHEDULE-RECORD FROM WS-LOAN-HEADER
           WRITE SCHEDULE-RECORD FROM WS-HEADER-LINE

           DIVIDE INTEREST-RATE BY 1200
               GIVING WS-MONTHLY-RATE
           MOVE PRINCIPAL-AMOUNT TO WS-REMAINING-BALANCE

           PERFORM VARYING WS-PAYMENT-NUM FROM 1 BY 1
               UNTIL WS-PAYMENT-NUM > LOAN-TERM-MONTHS

               COMPUTE WS-INTEREST-PORTION ROUNDED =
                   WS-REMAINING-BALANCE * WS-MONTHLY-RATE

               COMPUTE WS-PRINCIPAL-PORTION =
                   MONTHLY-PAYMENT - WS-INTEREST-PORTION

               SUBTRACT WS-PRINCIPAL-PORTION
                   FROM WS-REMAINING-BALANCE

               IF WS-PAYMENT-NUM = LOAN-TERM-MONTHS
                   ADD WS-REMAINING-BALANCE TO WS-PRINCIPAL-PORTION
                   MOVE ZEROS TO WS-REMAINING-BALANCE
               END-IF

               MOVE WS-PAYMENT-NUM TO WS-DET-PERIOD
               MOVE MONTHLY-PAYMENT TO WS-DET-PAYMENT
               MOVE WS-INTEREST-PORTION TO WS-DET-INTEREST
               MOVE WS-PRINCIPAL-PORTION TO WS-DET-PRINCIPAL
               MOVE WS-REMAINING-BALANCE TO WS-DET-BALANCE
               WRITE SCHEDULE-RECORD FROM WS-DETAIL-LINE
           END-PERFORM.
