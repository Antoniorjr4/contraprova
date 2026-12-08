; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x44 (* 4 gain)))
 (= ?x44 4)))
(assert
 (let ((?x12 (* 5 gain)))
 (= ?x12 5)))
(assert
 (or (and (distinct (* 4 gain) 4) true) (and (distinct (* 5 gain) 5) true) (and (distinct (* 6 gain) 9) true)))
(check-sat)
