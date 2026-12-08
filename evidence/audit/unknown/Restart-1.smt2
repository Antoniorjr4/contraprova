; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x39 (* 6 gain)))
 (= ?x39 (- 1))))
(assert
 (let ((?x22 (* 1 gain)))
 (= ?x22 15)))
(assert
 (or (and (distinct (* 1 gain) 9) true) (and (distinct (* 6 gain) (- 1)) true) (and (distinct (* 1 gain) 15) true)))
(check-sat)
