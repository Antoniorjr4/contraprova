; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x27 (* 4 gain)))
 (= ?x27 (- 1))))
(assert
 (let ((?x20 (* 15 gain)))
 (= ?x20 15)))
(assert
 (or (and (distinct (* 9 gain) 9) true) (and (distinct (* 4 gain) (- 1)) true) (and (distinct (* 15 gain) 15) true)))
(check-sat)
