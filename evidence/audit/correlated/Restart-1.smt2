; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x26 (* 4 gain)))
 (= ?x26 4)))
(assert
 (let ((?x17 (* 3 gain)))
 (= ?x17 3)))
(assert
 (or (and (distinct (* 4 gain) 4) true) (and (distinct (* 3 gain) 3) true) (and (distinct (* 8 gain) 5) true)))
(check-sat)
