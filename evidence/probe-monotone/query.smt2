; benchmark generated from python API
(set-info :status unknown)
(declare-fun a_before () Int)
(declare-fun a_after () Int)
(declare-fun b_before () Int)
(declare-fun b_after () Int)
(assert
 (>= a_before 0))
(assert
 (<= a_before 1000000000))
(assert
 (>= a_after 0))
(assert
 (<= a_after 1000000000))
(assert
 (>= b_before 0))
(assert
 (<= b_before 1000000000))
(assert
 (>= b_after 0))
(assert
 (<= b_after 1000000000))
(assert
 (>= a_after a_before))
(assert
 (>= b_after b_before))
(assert
 (let (($x9 (< a_after a_before)))
(let ((?x16 (ite $x9 (- 1) (* (- a_after a_before) 1))))
(let ((?x13 (* (ite $x9 a_after (- a_after a_before)) 1)))
(and (distinct ?x13 ?x16) true)))))
(check-sat)
