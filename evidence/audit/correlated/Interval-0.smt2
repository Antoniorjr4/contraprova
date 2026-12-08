; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x14 (* 4 gain)))
 (= ?x14 4)))
(assert
 (let ((?x13 (* 7 gain)))
 (= ?x13 3)))
(assert
 (or (and (distinct (* 4 gain) 4) true) (and (distinct (* 7 gain) 3) true) (and (distinct (* 12 gain) 5) true)))
(check-sat)
