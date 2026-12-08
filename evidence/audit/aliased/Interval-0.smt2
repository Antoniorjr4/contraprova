; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x35 (* 4 gain)))
 (= ?x35 4)))
(assert
 (let ((?x14 (* 9 gain)))
 (= ?x14 5)))
(assert
 (or (and (distinct (* 4 gain) 4) true) (and (distinct (* 9 gain) 5) true) (and (distinct (* 18 gain) 9) true)))
(check-sat)
