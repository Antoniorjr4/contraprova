; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x17 (* 9 gain)))
 (= ?x17 (- 1))))
(assert
 (let ((?x15 (* 10 gain)))
 (= ?x15 15)))
(assert
 (or (and (distinct (* 3 gain) 9) true) (and (distinct (* 9 gain) (- 1)) true) (and (distinct (* 10 gain) 15) true)))
(check-sat)
