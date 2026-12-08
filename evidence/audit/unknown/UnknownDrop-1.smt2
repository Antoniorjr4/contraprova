; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x37 (* 6 gain)))
 (= ?x37 (- 1))))
(assert
 (let ((?x23 (* 1 gain)))
 (= ?x23 15)))
(assert
 (or (and (distinct (* 1 gain) 9) true) (and (distinct (* 6 gain) (- 1)) true) (and (distinct (* 1 gain) 15) true)))
(check-sat)
