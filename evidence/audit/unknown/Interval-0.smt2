; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x31 (* 4 gain)))
 (= ?x31 (- 1))))
(assert
 (let ((?x33 (* 19 gain)))
 (= ?x33 15)))
(assert
 (or (and (distinct (* 50 gain) 9) true) (and (distinct (* 4 gain) (- 1)) true) (and (distinct (* 19 gain) 15) true)))
(check-sat)
